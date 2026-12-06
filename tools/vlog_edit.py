#!/usr/bin/env python3
"""릴스 브이로그 편집기 — VLOG_STYLE.md 공식대로 렌더한다.

  python3 tools/vlog_edit.py render work/<이름>/vlog.json -o out/<이름>.mp4

plan(vlog.json) 형식 (시간은 모두 원본 기준 초):
{
  "source": "input.mp4",
  "face": "face.npy",              # (선택) [t, x, y] 얼굴 위치(0~1). 클립마다 자동 프레이밍
  "hook": {"small": "상병 외박 브이로그", "big": "새 러닝화 언박싱", "dur": 2.6},
  "clips": [
    {"s": 0.6, "e": 2.9},                              # 말하는 클립
    {"s": 19.5, "e": 35.0, "speed": 3, "tag": "언박싱"},  # 말 없는 행동 → 배속 b-roll
    {"s": 35.0, "e": 39.2, "cx": 0.42, "zoom": 1.0}     # 프레이밍 직접 지정
  ],
  "captions": [{"s": 0.65, "e": 2.86, "text": "안녕하세요 이강백입니다"}],
  "loudness": -11, "grade": "warm", "bgm": null, "bgm_volume": 0.25
}
"""
import argparse
import json
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from shorts_edit import FONTS, ass_time, measure_lufs, boost_loudness, sh  # noqa: E402

W, H, FPS = 1080, 1920, 30
BASE_ZOOM = 1.08      # 말하는 장면: 살짝 당겨서 얼굴을 화면 위 38% 지점에
PUSH = 0.045          # 클립마다 천천히 밀고 들어가는 줌 (켄 번즈)
FACE_Y = 0.38

# 화면 비율별 설정. plan의 "aspect": "vertical"(릴스·쇼츠, 기본) | "landscape"(유튜브 가로 1920x1080)
ASPECTS = {
    "vertical": {"size": (1080, 1920), "zoom": 1.08, "push": 0.045, "face_y": 0.38,
                 "cap": (62, 480), "hook_s": (46, 330), "hook_b": (92, 400), "tag": (58, 330, 8)},
    "landscape": {"size": (1920, 1080), "zoom": 1.0, "push": 0.03, "face_y": 0.36,
                  "cap": (60, 70), "hook_s": (40, 70), "hook_b": (96, 120), "tag": (46, 50, 7)},
}


def set_aspect(name):
    global W, H, BASE_ZOOM, PUSH, FACE_Y, CFG
    CFG = ASPECTS[name]
    W, H = CFG["size"]
    BASE_ZOOM, PUSH, FACE_Y = CFG["zoom"], CFG["push"], CFG["face_y"]


set_aspect("vertical")

GRADES = {
    # 따뜻하고 부드러운 필름 톤: 대비/채도 살짝 내리고, 중간톤 웜, 비네팅, 미세 그레인
    "warm": "eq=contrast=0.95:saturation=0.9:gamma=1.03:brightness=0.01,"
            "colorbalance=rm=0.05:gm=0.01:bm=-0.05:rh=0.03:bh=-0.03,"
            "vignette=angle=PI/5,noise=alls=5:allf=t",
    "none": "null",
}


def probe_wh(path):
    out = sh(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
              "stream=width,height:stream_side_data=rotation", "-of", "json", path]).stdout
    st = json.loads(out)["streams"][0]
    w, h = st["width"], st["height"]
    rot = next((abs(int(d.get("rotation", 0))) for d in st.get("side_data_list", [])), 0)
    return (h, w) if rot in (90, 270) else (w, h)


def frame_for(clip, face, sw, sh_):
    """원본에서 잘라낼 9:16 영역 (x, y, w, h)."""
    import numpy as np
    zoom = clip.get("zoom", BASE_ZOOM if clip.get("speed", 1) == 1 else 1.0)
    cx, cy = clip.get("cx"), clip.get("cy")
    if face is not None and (cx is None or cy is None):
        m = face[(face[:, 0] >= clip["s"]) & (face[:, 0] <= clip["e"])]
        if len(m):
            cx = float(np.median(m[:, 1])) if cx is None else cx
            cy = float(np.median(m[:, 2])) if cy is None else cy
    cx = 0.5 if cx is None else cx
    ch = sh_ / zoom
    cw = ch * W / H
    x = min(max(cx * sw - cw / 2, 0), sw - cw)
    y = 0.0 if cy is None else min(max(cy * sh_ - ch * FACE_Y, 0), sh_ - ch)
    ev = lambda v: int(round(v / 2)) * 2
    return ev(x), ev(y), ev(cw), ev(ch)


def atempo(speed):
    parts, s = [], speed
    while s > 2.0:
        parts.append("atempo=2.0")
        s /= 2.0
    parts.append(f"atempo={s:.4f}")
    return ",".join(parts)


class Timeline:
    def __init__(self, clips):
        self.items, o = [], 0.0
        for c in clips:
            sp = c.get("speed", 1)
            d = (c["e"] - c["s"]) / sp
            self.items.append((c["s"], c["e"], o, sp))
            o += d
        self.total = o

    def map(self, t):
        """원본 시간 → 출력 시간 (빠진 구간이면 None)."""
        for s, e, o, sp in self.items:
            if s <= t <= e:
                return o + (t - s) / sp
        return None


def build_ass(plan, tl, path):
    font = "Pretendard ExtraBold"
    head = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {W}", f"PlayResY: {H}",
        "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, "
        "Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        # 자막: 작고 깔끔한 흰 글씨, 두꺼운 테두리 대신 반투명 그림자
        f"Style: Cap,{font},{CFG['cap'][0]},&H00FFFFFF,&H00FFFFFF,&H70000000,&H90000000,0,0,0,0,100,100,0,0,1,2.2,2.5,2,90,90,{CFG['cap'][1]},1",
        f"Style: HookS,{font},{CFG['hook_s'][0]},&H00FFFFFF,&H00FFFFFF,&H70000000,&H90000000,0,0,0,0,100,100,0,0,1,2,2,8,80,80,{CFG['hook_s'][1]},1",
        f"Style: HookB,Pretendard Black,{CFG['hook_b'][0]},&H00FFFFFF,&H00FFFFFF,&H70000000,&H90000000,0,0,0,0,100,100,-1,0,1,3,3,8,80,80,{CFG['hook_b'][1]},1",
        f"Style: Tag,{font},{CFG['tag'][0]},&H00FFFFFF,&H00FFFFFF,&H70000000,&H90000000,0,0,0,0,100,100,1,0,1,2,2,{CFG['tag'][2]},60,60,{CFG['tag'][1]},1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
    ]
    ev = []
    add = lambda a, b, st, txt: ev.append(
        f"Dialogue: 0,{ass_time(a)},{ass_time(b)},{st},,0,0,0,,{txt}")
    hook = plan.get("hook")
    if hook:
        d = hook.get("dur", 2.6)
        if hook.get("small"):
            add(0, d, "HookS", r"{\fad(150,250)}" + hook["small"])
        add(0, d, "HookB", r"{\fad(150,250)\fscx92\fscy92\t(0,220,\fscx100\fscy100)}" + hook["big"])
    for s, e, o, sp in tl.items:
        clip = next(c for c in plan["clips"] if c["s"] == s and c["e"] == e)
        if clip.get("tag"):
            add(o, o + (e - s) / sp, "Tag", r"{\fad(120,120)}" + clip["tag"])
    for c in plan["captions"]:
        a, b = tl.map(c["s"]), tl.map(c["e"])
        if a is None or b is None:
            continue
        ev.append(f"Dialogue: 1,{ass_time(a)},{ass_time(b)},Cap,,0,0,0,,{c['text']}")
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(head + ev) + "\n")


def render(plan, out, work):
    import numpy as np
    set_aspect(plan.get("aspect", "vertical"))
    os.makedirs(work, exist_ok=True)
    src = plan["source"]
    sw, sh_ = probe_wh(src)
    face = np.load(plan["face"]) if plan.get("face") else None
    clips = plan["clips"]
    tl = Timeline(clips)

    # 클립마다 따로 잘라서(메모리 절약) 중간 파일로 만든 뒤 이어 붙인다
    parts = []
    for i, c in enumerate(clips):
        sp = c.get("speed", 1)
        d = (c["e"] - c["s"]) / sp
        x, y, cw, ch = frame_for(c, face, sw, sh_)
        push = c.get("push", PUSH if sp == 1 else 0.06)
        vf = (f"setpts=PTS/{sp},fps={FPS},crop={cw}:{ch}:{x}:{y},scale={W}:{H}:flags=lanczos,"
              f"scale=w='trunc({W}*(1+{push}*t/{d:.3f})/2)*2':h='trunc({H}*(1+{push}*t/{d:.3f})/2)*2'"
              f":eval=frame:flags=bicubic,crop={W}:{H},setsar=1")
        vol = c.get("volume", 1.0 if sp == 1 else 0.45)
        af = (f"{atempo(sp) if sp != 1 else 'anull'},volume={vol},aresample=48000,"
              f"afade=t=in:d=0.012,afade=t=out:st={max(d - 0.02, 0):.3f}:d=0.02")
        part = os.path.join(work, f"clip{i:02d}.mkv")
        sh(["ffmpeg", "-y", "-v", "error", "-ss", f"{c['s']:.3f}", "-t", f"{c['e'] - c['s']:.3f}",
            "-i", src, "-vf", vf, "-af", af, "-t", f"{d:.3f}", "-c:v", "libx264", "-preset", "veryfast",
            "-crf", "12", "-c:a", "pcm_s16le", part])
        parts.append(part)
    lst = os.path.join(work, "concat.txt")
    with open(lst, "w") as f:
        f.writelines(f"file '{p}'\n" for p in parts)
    fc = ["[0:v]null[cv]", "[0:a]anull[ca]"]

    ass = os.path.join(work, "subs.ass")
    build_ass(plan, tl, ass)
    grade = GRADES[plan.get("grade", "none")]
    esc = lambda p: p.replace("\\", "/").replace(":", r"\:")
    fc.append(f"[cv]{grade},subtitles='{esc(ass)}':fontsdir='{esc(FONTS)}',format=yuv420p[vout]")

    lufs = plan.get("loudness", -11)
    voice = ("[ca]highpass=f=80,acompressor=threshold=-22dB:ratio=3:attack=8:release=150:makeup=3"
             f"[voice]")
    fc.append(voice)
    inputs = ["-f", "concat", "-safe", "0", "-i", lst]
    if plan.get("bgm"):
        inputs += ["-stream_loop", "-1", "-i", plan["bgm"]]
        fc.append(f"[1:a]atrim=0:{tl.total:.3f},volume={plan.get('bgm_volume', 0.25)},"
                  f"afade=t=out:st={tl.total - 1.5:.3f}:d=1.5[bg]")
        fc.append("[voice]asplit[v1][v2]")
        fc.append("[bg][v2]sidechaincompress=threshold=0.05:ratio=4:attack=20:release=400[duck]")
        fc.append("[v1][duck]amix=inputs=2:normalize=0[mix]")
        last = "mix"
    else:
        last = "voice"
    fc.append(f"[{last}]loudnorm=I={max(lufs, -10.5)}:TP=-1.5:LRA=9,aresample=48000,"
              "alimiter=limit=0.89:attack=3:release=60:level=disabled[aout]")
    script = os.path.join(work, "filter.txt")
    with open(script, "w") as f:
        f.write(";\n".join(fc))
    sh(["ffmpeg", "-y", "-v", "error", *inputs, "-filter_complex_script", script,
        "-map", "[vout]", "-map", "[aout]", "-c:v", "libx264", "-preset", "medium", "-crf", "19",
        "-profile:v", "high", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        "-t", f"{tl.total:.3f}", out])
    boost_loudness(out, lufs, work)   # loudnorm 1패스가 모자라면 리미터로 목표까지
    print(f"완료: {out} ({tl.total:.1f}초, {measure_lufs(out):.1f} LUFS)")


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("render")
    r.add_argument("plan")
    r.add_argument("-o", "--out", required=True)
    a = ap.parse_args()
    plan = json.load(open(a.plan, encoding="utf-8"))
    base = os.path.dirname(os.path.abspath(a.plan))
    for k in ("source", "face", "bgm"):
        if plan.get(k) and not os.path.isabs(plan[k]):
            plan[k] = os.path.join(base, plan[k])
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    render(plan, a.out, os.path.join(base, "_vlog_work"))


if __name__ == "__main__":
    main()

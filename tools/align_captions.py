#!/usr/bin/env python3
# 사용법: python3 tools/align_captions.py caption_src.json 초안caps.json 출력caps.json 원본영상
"""자막 경계를 받아쓰기로 맞춘다: 경계 후보 t마다 [구간 시작, t]를 받아쓰기해서
기대 문장(앞부분 누적)과 가장 비슷한 t를 고른다."""
import sys, json, difflib, re, os
sys.path.insert(0, "tools"); import shorts_edit as se, sherpa_onnx
sr = 16000
x = se.load_audio_16k(sys.argv[4] if len(sys.argv) > 4 else "input.mp4")
enc, dec, tok = se.find_whisper()
rec = sherpa_onnx.OfflineRecognizer.from_whisper(encoder=enc, decoder=dec, tokens=tok, language="ko",
                                                task="transcribe", num_threads=os.cpu_count())
def tr(a, b):
    st = rec.create_stream(); st.set_option("max_tokens_per_second", "20")
    st.accept_waveform(sr, x[int(a*sr):int(b*sr)]); rec.decode_stream(st); return st.result.text
norm = lambda t: re.sub(r"[^가-힣0-9a-zA-Z]", "", t)
segs = json.load(open(sys.argv[1])); prev = {c["text"]: c for c in json.load(open(sys.argv[2]))}
caps = []
for s, e, parts in segs:
    if len(parts) == 1:
        caps.append([s, e, parts[0]]); continue
    bounds = [s]
    for k in range(1, len(parts)):
        want = norm("".join(parts[:k])); rest = norm("".join(parts[k:]))
        guess = prev[parts[k]]["s"] + 0.08
        best = None
        for i in range(-8, 9):
            t = round(guess + i * 0.1, 2)
            if t <= bounds[-1] + 0.3 or t >= e - 0.25: continue
            left = norm(tr(s, t))
            # 왼쪽은 기대 앞부분과 비슷해야 하고, 다음 문장 글자가 섞이면 감점
            sc = difflib.SequenceMatcher(None, left, want).ratio() - 0.5 * max(0, len(left) - len(want)) / max(len(want), 1)
            if best is None or sc > best[0] + 1e-6: best = (sc, t, left)
        bounds.append(best[1]); print(f"  {parts[k-1]!r:30} | {best[1]:.2f}  left={best[2]}", flush=True)
    bounds.append(e)
    for p, a, b in zip(parts, bounds[:-1], bounds[1:]): caps.append([a, b, p])
out = []
for i, (a, b, t) in enumerate(caps):
    a = max(0, a - 0.08)
    if i + 1 < len(caps) and caps[i+1][0] - 0.08 - b < 0.4: b = caps[i+1][0] - 0.08
    out.append({"s": round(float(a), 2), "e": round(float(b), 2), "text": t})
json.dump(out, open(sys.argv[3], "w"), ensure_ascii=False, indent=0)

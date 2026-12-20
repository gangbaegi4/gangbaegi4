# ATREUS 로고 광고: 힉스필드 프롬프트

레퍼런스(@spikeandred, "MARTIAL SWOOSH ARTS")의 **공식만** 가져왔다. 지킨 것은 세 가지다.
- 로고 하나가 장면마다 다른 재질로 등장한다.
- 컷마다 한 마디.
- 고급과 B급을 섞고, 글자는 넣지 않는다.

콘셉트, 장소, 소품, 화면 질감은 전부 새로 정했다.

## 레퍼런스와 다른 점

| | 레퍼런스 | ATREUS |
|---|---|---|
| 콘셉트 | 세상 모든 물건에 로고가 박혀 있다 | **"신화가 동네에 내려왔다"**: Atreus(그리스 미케네의 왕)의 신화적 고급감(대리석, 황금 가면, 월계관)이 한국 B급 일상(목욕탕, 편의점, 포장마차, 노래방, 배달통, 이발소)과 부딪힌다 |
| 질감 | 4:3 필름 입자, 바랜 색 | **9:16, Y2K 디카, 정면 직광 플래시**: 쨍한 흰빛, 짙은 검정, 빨강·금색 강조 |
| 장소 | 미국·일본 스트리트 | 서울 골목과 동네 |
| 음악 | 약 90BPM | **100BPM**: 트로트·국악 샘플 + 808 베이스(폰크 느낌). 한 마디는 2.4초 |
| 컷 전환 | 정지된 로고를 보여 주는 컷 | 컷 끝마다 움직임이 다음 컷으로 이어지는 **매치컷**(돌리기, 내려치기, 줌) |

## 만드는 순서 (로고가 뭉개지지 않게)
1. 로고 PNG(투명 배경)를 레퍼런스 이미지로 넣고 **각 컷의 첫 프레임 이미지**를 만든다. 이미지 모델은 Nano Banana Pro나 GPT Image처럼 레퍼런스를 잘 따르는 모델이 좋다.
2. 로고가 정확한 이미지만 골라서 **이미지→영상**(Kling, Veo, Seedance 등)으로 3~5초짜리를 만든다. 움직임은 작게 준다. 많이 움직이면 로고가 녹아내린다.
3. 영상마다 가장 좋은 2.4초를 잘라 100BPM 박자에 맞춰 붙인다. 엔딩만 4.8초로 둔다.
4. 엔딩의 ATREUS 글자는 AI로 만들지 말고 편집할 때 실제 로고를 얹는다.

## 모든 프롬프트 뒤에 붙일 공통 스타일

```
vertical 9:16, shot on a 2003 CCD point-and-shoot digicam with harsh direct on-camera flash, blown highlights, deep crushed blacks, slight chromatic aberration, subtle digital noise, saturated red and gold accents, editorial luxury meets Korean street kitsch, no text, no watermark, the ATREUS logo from the reference image reproduced exactly, sharp and centered
```

---

## 컷 목록 (9컷, 약 24초)

### 1. 목욕탕 금비누 (0.0–2.4)
**이미지**
```
Close-up of a bar of old-school green Korean bathhouse soap with the ATREUS logo deeply carved into it, edges gilded with 24k gold leaf, sitting on wet sky-blue mosaic tiles, water droplets, a pink plastic bath stool and a yellow scrub towel blurred in background, steam
```
**영상**
```
Slow push-in, a single water drop falls onto the logo and splashes, steam drifting, flash flicker on the last frame
```

### 2. 편의점 얼음 조각 (2.4–4.8)
**이미지**
```
Inside a Korean convenience store at 3am, fluorescent lights, an ice-cream freezer with a frosted glass lid, inside it lies a crystal-clear ice sculpture of the ATREUS logo filled with floating gold flakes, surrounded by cheap popsicles in colorful wrappers
```
**영상**
```
A hand slides the freezer lid open quickly from left to right, cold fog spills out, camera tilts down onto the ice logo
```
(손이 왼쪽에서 오른쪽으로 쓸고 지나가는 움직임이 다음 컷으로 이어진다)

### 3. 노래방 대리석 조각상 (4.8–7.2)
**이미지**
```
A classical white marble Greek statue of a bearded king, wearing an oversized black velour tracksuit with the ATREUS logo embroidered in gold on the chest, holding a karaoke microphone, inside a cramped Korean noraebang room with a disco ball, tambourine on the table, purple and red laser lights
```
**영상**
```
Disco ball lights sweep across the statue, camera does a fast whip-pan from right to the statue and settles, tambourine shakes on the beat
```

### 4. 악어가죽 배달통 (7.2–9.6)
**이미지**
```
A Korean delivery scooter parked in a narrow rainy Seoul alley at night, its rear delivery box fully wrapped in glossy black crocodile leather with a polished gold ATREUS logo plaque, red neon sign reflections on wet asphalt, puddles
```
**영상**
```
Low angle, the scooter's taillight blinks red, rain falls, slow dolly toward the gold plaque, a puddle splash on the final beat
```

### 5. 포장마차 황금 가면 (9.6–12.0)
**이미지**
```
An ancient Mycenaean-style hammered gold funeral mask with the ATREUS logo engraved on its forehead, resting on a red plastic table in an orange tent pocha (Korean street food tent), green soju bottles, small shot glasses, steaming fish cake skewers, warm tent glow mixed with harsh flash
```
**영상**
```
A hand clinks two soju shot glasses in front of the mask, liquid splashes in slow motion, steam rises past the gold mask, camera holds steady
```
(잔을 부딪치는 순간을 박자에 맞춘다)

### 6. 황금 케틀벨 주조 (12.0–14.4)
**이미지**
```
Dark foundry, molten gold being poured from a crucible into a black sand mold shaped like a kettlebell with the ATREUS logo on its side, sparks flying, glowing orange light, a beat-up Korean gym in the background with old green rubber floor mats
```
**영상**
```
Molten gold fills the mold in slow motion, sparks burst, smash cut feel at the end as a hand slams a finished gold kettlebell down
```
(내려치는 동작이 그대로 다음 컷으로 넘어간다)

### 7. 인형뽑기 보석 (14.4–16.8)
**이미지**
```
Inside a neon Korean claw machine arcade, the glass box is full of cheap plush toys, and in the center sits a diamond-encrusted platinum ATREUS logo on a velvet cushion, pink and cyan neon, flash reflection on the glass
```
**영상**
```
The metal claw descends and grabs the diamond logo, lifts it slowly, diamonds sparkle with light flares
```

### 8. 동네 이발소 (16.8–19.2)
**이미지**
```
Back of a man's head in a retro Korean neighborhood barbershop, the ATREUS logo freshly shaved into a skin fade in perfect detail, a spinning red-white-blue barber pole in the corner, vintage leather barber chair, gold chain on his neck, harsh flash
```
**영상**
```
The barber chair slowly rotates, revealing the shaved logo, barber pole spinning, a puff of talcum powder on the beat
```
(의자가 도는 움직임이 엔딩 줌으로 이어진다)

### 9. 엔딩: 아파트 옥상의 대리석 모노리스 (19.2–24.0, 2마디)
**이미지**
```
Dawn on the rooftop of an old Seoul apartment complex, laundry hanging on lines, satellite dishes and blue water tanks, in the center stands a massive black marble monolith carved in the shape of the ATREUS logo with gold veins, first sunlight hitting its edge, city skyline in haze behind
```
**영상**
```
Slow epic crane up and push-in toward the monolith, laundry flutters in the wind, sun flare blooms across the logo, then hold still
```
마지막 1초에 편집으로 실제 ATREUS 로고나 글자를 정중앙에 얹고, 음악을 딱 끊는다.

---

## 음악 (힉스필드 오디오 생성)
```
100 BPM hard phonk beat with a chopped Korean trot vocal sample and a gayageum riff, heavy 808 bass, cowbell, punchy and swaggering, instrumental, 24 seconds, ends with a hard stop
```

## 다음 대안 컷 (마음에 안 드는 컷과 교체용)
- 찜질방 구운 계란 껍질을 벗기면 안이 금, 로고가 각인됨
- 지하철 손잡이가 금 로고 모양, 흔들리는 객차
- 동네 시장 생선가게 얼음 위에 놓인 은빛 로고 조각
- 할머니 보자기를 풀면 벨벳 위 루비 로고

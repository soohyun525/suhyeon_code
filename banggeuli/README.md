# 뱅글이 (Banggeuli) — 고화질 앱 루프

기존 뱅글이 루프 6종을 큰 화면(발표 자료, 랜딩 히어로)에 올려도 깨지지 않도록 다시 뽑은 것.
캐릭터 디자인은 그대로이고, 해상도·외곽·잔티만 손봤다.

| 루프 | 내용 |
| --- | --- |
| `coffee` | 커피 들고 손 흔들기 |
| `phone` | 폰 보며 화면 가리키기 |
| `laptop` | 앉아서 노트북 |
| `celebrate` | 컨페티 만세 |
| `coin` | 별 코인 들기 |
| `sleepy` | 꾸벅꾸벅 |

모두 1080×1080, 24fps, 120프레임(5초), 무한 루프.

## 파일

```
export/webm/<루프>.webm        투명 WebM (VP9 + 알파)
export/webp/<루프>.webp        투명 애니메이션 WebP
export/mp4/<루프>_white.mp4    흰 배경 MP4 (파워포인트·키노트용)
export/png/<루프>.png          투명 정지 컷 (첫 프레임)
export/overview.jpg            6종 한눈에 보기
```

### 어디에 무엇을 쓰나

- **웹·앱**: `webm`을 쓰고, 알파 WebM을 못 트는 Safari·iOS에는 `webp`를 대체로 둔다.
- **파워포인트·키노트**: 투명 WebM과 애니메이션 WebP는 재생이 보장되지 않는다.
  움직임이 필요하면 `mp4`(흰 배경 슬라이드에 그대로 올리면 경계가 안 보인다),
  배경색이 있는 슬라이드에는 `png` 정지 컷을 쓴다.

## 기존 에셋에서 바뀐 점

- **해상도** 512px → 1080px. 720p 원본 영상을 Real-ESRGAN으로 4배 올린 뒤 줄였고,
  뭉개진 털결은 원본의 고주파 성분을 되얹어 살렸다.
- **외곽** 계단 현상과 회색 테두리가 있던 알파를 색 기반으로 다시 계산했다.
  어두운 배경에서 보이던 흰 번짐도 털색으로 정리했다.
- **바닥 잔티** 발밑에 남아 있던 바닥 조각을 지우고, 접지 그림자는 반투명 검정 레이어로 분리했다.
  밝은 배경에서는 자연스러운 그림자로 보이고 어두운 배경에서는 사라진다.
- **프레임 순서** `celebrate` `coin` `sleepy`는 기존 WebP·WebM의 프레임이 뒤섞여 있었다
  (10번째 프레임 뒤에 100번대가 끼어듦). 원본 영상 순서로 바로잡았다.
- **눈** 기존 알파에서 눈동자에 뚫려 있던 구멍을 메웠다.
- **폰** 화면 가리키는 팔의 갈라진 손가락을 하나의 뭉툭한 손으로 합쳤고,
  폰은 얇은 베젤과 작은 다이내믹 아일랜드를 가진 아이폰 18 Pro 풍 전면으로 바꿨다.
  (출시 전 보도된 디자인을 바탕으로 직접 그린 것으로, 실제 제품 이미지가 아니다.)

## 다시 만들기

`hires/`의 스크립트 순서. Python 3 + `torch` `opencv-python-headless` `pillow` `ultralytics`, ffmpeg 필요.
Real-ESRGAN 가중치는 `realesr-general-x4v3.pth`.

```bash
# 폰 루프만: 폰·팔 추적 → 손 보정 → 새 폰 레이어
python3 hires/track_phone.py phone.mp4 masks.npz
python3 hires/retouch_phone.py paw     phone_frames/ masks.npz phone_fix/
python3 hires/retouch_phone.py overlay phone_fix/    masks.npz phone_overlay/

# 공통: 업스케일 → 배경 분리 → 인코딩
python3 hires/upscale.py realesr-general-x4v3.pth coffee.mp4 up/coffee
python3 hires/matte.py coffee.mp4 up/coffee coffee_old.webp rgba/coffee      # 폰은 --overlay phone_overlay/
hires/encode.sh rgba/coffee coffee export
```

`matte.py`는 기존 512px WebP의 알파를 "대략 어디가 캐릭터인지" 힌트로만 쓰고,
털 경계는 원본 색에서 새로 계산한다.

## 2D 단순화 버전

3D 털 인형을 작은 화면과 벡터 애니메이션에서도 쓸 수 있게 평면 도형으로 줄인 것.
남긴 것은 다섯 가지뿐이다: 곱슬을 뜻하는 올록볼록한 둥근 몸, 매끈한 얼굴 패치,
구슬 눈 두 개, 짧은 미소, 손가락 없는 뭉툭한 손발.

```
export/flat/svg/<포즈>.svg           일러스트용 (곱슬 무늬 있음)
export/flat/svg/<포즈>-simple.svg    48–96px용 (곱슬 무늬 없음)
export/flat/svg/mark.svg             얼굴 마크 (32–48px)
export/flat/svg/mark-mini.svg        얼굴 마크, 패치 없음 (16–24px)
export/flat/svg/mark-detective.svg   탐정 모자 쓴 얼굴 마크
export/flat/png/                     위 일러스트·마크의 1024px 투명 PNG
export/flat/sheet.png                한눈에 보기
```

포즈: `default` `coffee` `phone` `laptop` `celebrate` `coin` `sleepy` `detective` `inspect`

- `detective`는 탐정 모자 + 돋보기, `inspect`는 돋보기를 눈에 댄 포즈.
  "찾아주고 따져봐 주는" 똑똑한 면을 보여줄 때 쓴다.
- 모자는 어느 포즈에나 씌울 수 있다: `svg('coin', 'full', 512, { hat: true })`

다시 만들기 (Node + Playwright Chromium):

```bash
node flat/build.mjs
```

## 짤 (고화질)

```
export/meme/unsubscribe_ko_4k.png / .jpg    "끝까지 찾아내서… 반드시 구독 취소 할 거야." 3840×2160
export/meme/unsubscribe_en_4k.png / .jpg    영문판
```

1280×720 원본을 `hires/upscale_image.py`로 3배 올린 것. 자막은 새로 조판하지 않고 함께 업스케일했다.
휴대폰 뒷면은 `hires/phone_back.py`로 기존의 맨 렌즈 두 개를 지우고 세로 알약형 카메라 범프(렌즈 2개 + 플래시)를 원근에 맞춰 그려 넣었다.

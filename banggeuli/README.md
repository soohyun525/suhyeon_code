# 뱅글이 (Banggeuli)

금융 AI 어시스턴트 캐릭터. 동물도 로봇도 사람도 아닌, 낮고 넓은 돔 하나와 머리 위 컬 하나.

- **이름**: 뱅글뱅글(돌며 생각하는 컬) · 방글방글(웃는 얼굴) · 뱅크
- **한 줄**: 낮은 자리에서 올려다보며, 한발 먼저 가 있는 작은 금융 짝꿍
- **성격 → 조형**
  - 친근·다정: 모서리 없는 돔, 분홍 볼
  - 정확·단정: 좌우 대칭, 외곽선 없는 면, 색 4개
  - 지지·낮은 자세: 가로 4 : 세로 3 비율, 아래로 몰린 얼굴
  - 한발 앞: 컬과 시선이 먼저 움직이고 몸이 따라감
  - 힙: 페리윙클 블루 + 라임 포인트 하나
- **하지 않는 것**: 동물 기호(귀·꼬리), 성별 기호(속눈썹·리본), 화난 눈썹, 내려다보는 각도, 돈 자랑 포즈

## 컬러

| 이름 | HEX | 용도 |
| --- | --- | --- |
| 뱅글 블루 | `#6E7DFF` | 몸, 컬 |
| 딥 블루 | `#5463EE` | 발, 팔 |
| 잉크 | `#12173D` | 눈, 입 |
| 볼 핑크 | `#FF9DB5` | 볼, 하트 |
| 라임 | `#C9F24B` | 완료·알림 효과에만 |

## 파일

```
src/character.js      파라메트릭 벡터 캐릭터 (포즈 9종, 애니메이션 5종)
scripts/render.mjs    SVG → PNG 프레임 → WebP / WebM 내보내기
export/svg            포즈별 SVG 원본
export/webp           포즈별 정지 WebP (1024px, 투명)
export/webp-animated  애니메이션 WebP (512px, 30fps, 무한 루프)
export/webm           WebM VP9 알파 (512px, 30fps)
```

포즈: `default` `hello` `think` `done` `cheer` `surprise` `empathy` `wink` `ahead`
애니메이션: `idle`(3s) `hello`(2s) `think`(2.4s) `done`(2.4s) `cheer`(2.4s)

다시 내보내기 (Playwright Chromium과 ffmpeg 필요):

```bash
node banggeuli/scripts/render.mjs
```

## 웹에서 쓰기

투명 WebM은 Safari·iOS에서 알파가 재생되지 않으므로 애니메이션 WebP를 대체로 둔다.

```html
<video autoplay loop muted playsinline width="160" height="160"
       poster="export/webp/banggeuli-default.webp">
  <source src="export/webm/banggeuli-idle.webm" type="video/webm">
</video>
<!-- Safari·iOS -->
<img src="export/webp-animated/banggeuli-idle.webp" width="160" height="160" alt="뱅글이">
```

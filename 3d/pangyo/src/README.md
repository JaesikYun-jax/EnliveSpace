# 판교원9단지 3D 둘러보기

사진에서 방 치수와 카메라 위치를 역산해 Blender 로 다시 짓고, 조명을 구워 three.js 로 보여준다.
거실·주방·현관·침실 A/B/C·욕실 A/B 를 걸어 다닐 수 있다.
포트폴리오 상세 `/project/6.html` 에서 들어온다(`projects-data.mjs` 의 `tour3d`). `noindex` 이고 사이트맵에는 넣지 않는다.
`npm run build` 는 이 폴더를 건드리지 않는다. `npm run test` 는 파일과 비교 사진이 모두 열리는지 확인한다.

- 보기: 저장소 루트에서 정적 서버를 띄우고 `/3d/pangyo/`
- `cameras.json` — 사진의 카메라 위치·화각과 방 치수(미터). 회색 패널 폭 800mm, 천장 2.28m 를 기준으로 삼은 **추정치**이며 도면이 아니다. 사진에 안 나온 부분(방 사이 벽 두께, 가려진 구석)은 짐작으로 채웠다
- `build_scene.py` 거실·주방·현관 / `build_rooms.py` 침실·욕실·방문 / `lights.py` 낮·저녁 조명 / `materials.json` 재질 (Blender 와 뷰어가 함께 쓴다)
- `prepare.py` 라이트맵 UV·방별 glb / `compress.mjs` glb 압축 / `walk.py` 걸을 수 있는 칸 → `walk.json`
- `viewer.js` 뷰어 소스 → `../viewer.js` 번들. 방별 밝기는 `SPACE`, 문은 `DOORS`, 비교 사진과 노출값은 `PHOTOS`
- `../tex/` 는 완성본이 원본이다. `make_textures.py` 는 처음 만든 거실·주방 텍스처용이고, 이후 사진에 맞춰 다시 만든 것(fabric, rug, bear, birch, teak, btile, door, linen_n 등)은 여기서 재생성되지 않는다 — 돌리면 덮어쓰니 주의

| 고친 것 | 다시 돌릴 것 |
| --- | --- |
| 방·가구·조명 | `build.sh` 전체 |
| 화면·문구·비교 사진·재질 색과 거칠기 | `pack.sh` 만 (몇 초) |

`viewer.js` 의 `RANGE` 와 `pack.sh` 의 인코딩 값(4)은 같아야 한다.

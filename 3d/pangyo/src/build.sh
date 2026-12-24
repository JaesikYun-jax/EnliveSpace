#!/bin/bash
# 전체 재생성: ./build.sh <작업폴더> <three 패키지 경로> <도구 폴더>
#   도구 폴더: npm i esbuild @gltf-transform/core @gltf-transform/extensions @gltf-transform/functions meshoptimizer 를 해 둔 곳
#   필요: Blender 5.x, python(numpy, opencv-python-headless) = PY 환경변수
# 이불은 천 시뮬레이션이라 지을 때마다 조금씩 달라진다 → 방 .glb 와 라이트맵은 항상 같은 빌드에서 나온 것끼리 써야 한다
set -eo pipefail; W=$(mkdir -p "$1/glb" "$1/out" && cd "$1" && pwd); D=$(cd "$(dirname "$0")" && pwd); O=$(cd "$D/.." && pwd)
OUT=$W/scene.blend blender -b --factory-startup -P "$D/build_scene.py" | { grep -E 'OBJ|Error' || true; }
blender -b "$W/scene.blend" -P "$D/walk.py" -- "$D/walk.json" | { grep -E 'Error|Traceback' || true; }
blender -b "$W/scene.blend" -P "$D/prepare.py" -- "$W/prep.blend" "$W/glb" | { grep -E 'LM|GLB|Error' || true; }
A=(); for f in room bed-a bed-b bed-c bath-a bath-b; do A+=("$W/glb/$f.glb" "$W/out/$f.glb"); done; node "$D/compress.mjs" "$3" "${A[@]}"
"$D/bake_all.sh" "$W"
cp "$W"/out/*.glb "$O/"; "$D/pack.sh" "$W" "$2" "$3"

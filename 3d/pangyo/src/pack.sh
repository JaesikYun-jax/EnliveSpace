#!/bin/bash
# 라이트맵 인코딩 + 뷰어 번들만 다시: ./pack.sh <작업폴더> <three 패키지> <도구 폴더>  (작업폴더에 bake/ 가 없으면 번들만)
set -e; W=$1; THREE=$2; ES=$3/node_modules/.bin/esbuild; D=$(cd "$(dirname "$0")" && pwd); O=$D/..; PY=${PY:-python3}; mkdir -p "$O/lightmap"
A=(); for f in "$W"/bake/*_dn.npy; do [ -e "$f" ] || continue; n=$(basename "$f" _dn.npy); case $n in shell*|items*) z="4096 2048";; bed-*) z="2048 1024";; *) z="1536 768"; n=${n%_day};; esac
  for s in $z; do A+=("$f" "$O/lightmap/${n}_$s.webp" $s); done; done
[ ${#A[@]} -eq 0 ] || "$PY" "$D/encode.py" 4 "${A[@]}"
"$PY" - "$D" <<'P'
import json, sys; d = sys.argv[1]; D = json.load(open(d + '/cameras.json')); S = {'living-03': [1500, 1000], 'entrance-05': [1000, 1500], 'hero-after': [1500, 1000], **D['size']}
json.dump({k: {'c': [round(v, 5) for v in D['cams'][k]], 'size': S[k]} for k in ('living-01', 'hero-after', 'living-17', 'living-03', 'entrance-05', 'kitchen-01', 'bed-a-hero-after', 'bed-a-05', 'bed-a-01', 'bed-a-02', 'bath-b-hero-after', 'bath-b-02', 'bed-b-01', 'bed-b-02', 'bed-c-hero-after', 'bed-c-01', 'bed-c-02', 'bath-a-hero-after', 'bath-a-01')}, open(d + '/photo-cams.json', 'w'))
P
"$ES" "$D/viewer.js" --bundle --minify --format=esm --alias:three="$THREE/build/three.module.js" --alias:three/addons="$THREE/examples/jsm" --outfile="$O/viewer.js" --legal-comments=eof

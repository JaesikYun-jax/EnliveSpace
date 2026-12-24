#!/bin/bash
# bake_all.sh <작업폴더> [항목:조명 ...]  — 라이트맵 굽기 + 노이즈 제거. 항목을 안 주면 전부 (욕실은 창이 없어 조명이 한 가지)
set -eo pipefail; W=$1; shift; D=$(cd "$(dirname "$0")" && pwd); mkdir -p "$W/bake"
[ $# -gt 0 ] || set -- shell:day items:day shell:evening items:evening bed-{a,b,c}:day bed-{a,b,c}:evening bath-{a,b}:day
A=(); for x in "$@"; do o=${x%:*}; m=${x#*:}; case $o in shell|items) q="4096 80";; bed-*) q="2048 96";; *) q="1536 96";; esac
  blender -b "$W/prep.blend" -P "$D/bake.py" -- $o $m $q "$W/bake/${o}_$m.exr" 2>&1 | grep -E 'BAKED|Error|Traceback'; A+=("$W/bake/${o}_$m.exr" "$W/bake/${o}_${m}_dn.exr"); done
blender -b --factory-startup -P "$D/denoise.py" -- "${A[@]}" 2>&1 | grep -E 'DENOISED|Error|Traceback'

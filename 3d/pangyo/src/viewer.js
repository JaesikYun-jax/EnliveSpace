// 판교원9단지 3D 둘러보기 — 상태는 모두 Blender 좌표(x: 창→주방, y: TV벽→소파벽, z: 위)로 들고, 그릴 때만 three 좌표로 바꾼다.
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { Reflector } from 'three/addons/objects/Reflector.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import MATS from './materials.json';
import CAMS from './photo-cams.json';
import WALK from './walk.json';

const $ = (s) => document.querySelector(s);
const canvas = $('#view');
const RANGE = 4; // encode.py 와 같은 값
const EYE = 1.35;
const T = (x, y, z) => new THREE.Vector3(x, z, -y);
const reduce = matchMedia('(prefers-reduced-motion: reduce)').matches;
const small = Math.min(screen.width, screen.height) < 700;
const clamp = (v, a, b) => Math.min(b, Math.max(a, v));
const ease = (t) => (t < .5 ? 4 * t * t * t : 1 - (-2 * t + 2) ** 3 / 2);

let renderer;
try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, powerPreference: 'high-performance' }); }
catch { $('#loading').classList.add('fail'); $('#load-text').textContent = '이 브라우저에서는 3D 화면을 열 수 없어요. 다른 브라우저로 접속해 주세요.'; throw new Error('no webgl'); }
renderer.toneMapping = THREE.NeutralToneMapping;
const scene = new THREE.Scene(); const BACK = { plan: new THREE.Color('#e4e1db'), walk: new THREE.Color('#38342f') }; scene.background = BACK.walk; // 걸을 때는 문틈이 어둡게 보이도록
const camera = new THREE.PerspectiveCamera(60, 1, .05, 80);

// ── 공간 ────────────────────────────────────────────────────
// box: Blender 좌표 [x0,x1,y0,y1,높이] — 반사 보정과 현재 위치 판정. env: 반사를 찍는 자리. win: 낮빛이 들어오는 창 (벽지·직물 요철의 음영 방향)
const SPACE = {
  main: { t: '거실·주방', box: [0, 11.05, 0, 4.37, 2.28], env: [4.4, 2.0, 1.25], win: [0, 2.2, 1.2] },
  'bed-a': { gain: .84, eve: [1.27, 1.21, 1.12], t: '침실 A', box: [0, 4.72, 4.1, 7.42, 2.28], env: [2.9, 5.6, 1.35], win: [0, 5.4, 1.2] },
  'bed-b': { gain: .84, eve: [1.12, 1.08, 1], t: '침실 B', box: [.05, 4.6, -2.75, -.15, 2.28], env: [2.7, -1.3, 1.3], win: [0, -1.5, 1.2] },
  'bed-c': { gain: .76, eve: [1.12, 1.08, 1], tint: { birch: '#f2d9c4' }, t: '침실 C', box: [6.54, 10.7, 4.5, 7.7, 2.28], env: [8.2, 5.5, 1.3], win: [8.3, 7.7, 1.2] },
  'bath-a': { gain: 0.8, t: '욕실 A', box: [4.77, 6.73, -2.34, -1.25, 2.034], env: [5.7, -1.6, 1.35], win: [5.4, -1.7, 2.0], fixed: true },
  'bath-b': { gain: 0.84, t: '욕실 B', box: [4.9, 6.29, 5.99, 7.93, 2.05], env: [5.5, 6.7, 1.35], win: [5.5, 6.9, 2.0], fixed: true },
};
// h: 경첩 자리, a: 다 열렸을 때 각도, z: 닫혀 있으면 막히는 칸, ab: 문이 잇는 두 공간
const DOORS = {
  glass: { h: [6.382, .225], a: 1.45, z: [6.1, 6.68, .2, 1.14], ab: ['main', 'main'], t: '유리 중문' },
  d1: { h: [4.716, 4.15], a: 1.42, z: [4.55, 5.0, 4.15, 5.13], ab: ['main', 'bed-a'] },
  d2: { h: [6.543, 4.66], a: -1.42, z: [6.26, 6.72, 4.66, 5.49], ab: ['main', 'bed-c'] },
  d3: { h: [4.588, -1.02], a: 2.75, z: [4.42, 4.87, -1.02, -.28], ab: ['main', 'bed-b'] },
  d4: { h: [4.84, -1.248], a: -1.45, z: [4.84, 5.49, -1.36, -1.0], ab: ['main', 'bath-a'] },
  d5: { h: [4.9, 6.744], a: -2.65, z: [4.6, 5.06, 6.74, 7.37], ab: ['bed-a', 'bath-b'] },
};
for (const [k, d] of Object.entries(DOORS)) { d.k = k; d.open = false; d.v = 0; d.pivot = new THREE.Group(); d.pivot.position.copy(T(...d.h, 0)); d.sides = {}; }
const inR = (r, x, y) => x > r[0] && x < r[1] && y > r[2] && y < r[3];
const zoneAt = (x, y) => Object.keys(SPACE).find((k) => k !== 'main' && inR(SPACE[k].box, x, y)) ?? 'main';

// ── 재질 ────────────────────────────────────────────────────
const manager = new THREE.LoadingManager();
manager.onProgress = (_, n, t) => { $('#bar').style.transform = `scaleX(${n / t})`; };
let texL = new THREE.TextureLoader(manager); // 방을 불러올 때는 그 방 전용 로더로 바꿔 끼운다
const uMix = { value: 0 }, uPlan = { value: 0 }; // uPlan: 전체 보기에서 벽에 가려졌던 뒷면이 까맣게 보이지 않게 하는 최소 밝기
const maxTex = renderer.capabilities.maxTextureSize;
const lmSize = small || maxTex < 8192 ? 2048 : 4096;
const lmTex = (n, size = lmSize) => { const t = texL.load(`lightmap/${n}_${size}.webp`); t.flipY = false; t.channel = 1; t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 4; return t; };
const LM = { shell: [lmTex('shell_day'), lmTex('shell_evening')], items: [lmTex('items_day'), lmTex('items_evening')] };
const baseTex = {};
function tex(d, name = d.tex, data = false) {
  const k = name + d.size; if (baseTex[k]) return baseTex[k];
  const t = texL.load(`tex/${name}.webp`); t.flipY = false; t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = data ? THREE.NoColorSpace : THREE.SRGBColorSpace; t.anisotropy = 8;
  t.repeat.set(1 / d.size[0], 1 / d.size[1]); t.offset.y = 1 - 1 / d.size[1]; return (baseTex[k] = t);
}
const C = THREE.ShaderChunk;
const need = (s, a, b) => { if (!s.includes(a)) throw new Error('shader chunk 변경됨: ' + a); return s.replace(a, b); };
// 1) 낮/저녁 라이트맵을 섞고 2) 환경맵은 정반사만 쓰고 3) 방 크기에 맞춰 반사 방향을 보정한다
const fragMaps = need(need(need(need(C.lights_fragment_maps,
  'texture2D( lightMap, vLightMapUv );', 'mix( texture2D( lightMap, vLightMapUv, LMBIAS ), texture2D( uLight2, vLightMapUv, LMBIAS ) * vec4( uEve, 1. ), uMix );'),
  'irradiance += lightMapIrradiance;', `irradiance += lightMapIrradiance * pow( max( dot( lightMapIrradiance, vec3( .3333 ) ), .03 ) / 2.3, .24 ); // 사진기의 명암 차: 어두운 곳은 더 가라앉고 창가는 더 밝게
  #ifdef RELIEF
    { vec3 L = normalize( ( viewMatrix * vec4( mix( normalize( uWin - vWP ), vec3( .45, .85, .28 ), uMix ), 0. ) ).xyz ); float d0 = dot( nonPerturbedNormal, L );
      irradiance *= clamp( 1. + RELIEF * ( dot( normal, L ) - d0 ) / ( abs( d0 ) + .3 ), .45, 1.7 ); }
  #endif`), 'irradiance += getIBLIrradiance( geometryNormal );', 'irradiance = max( irradiance, uMin * vec3( 1., .97, .93 ) ); if ( uTop > 0. && vWP.y > 2.2 && abs( normalize( cross( dFdx( vWP ), dFdy( vWP ) ) ).y ) > .5 ) irradiance = max( irradiance, vec3( uTop ) ); irradiance = max( irradiance, vec3( uPlan ) );'),
  'radiance += iblRadiance;', 'radiance += iblRadiance * mix( .15, 1., smoothstep( .0, 1.6, dot( irradiance, vec3( .333 ) ) ) );');
const envPars = need(C.envmap_physical_pars_fragment, 'reflectVec = transformDirectionByInverseViewMatrix( reflectVec, viewMatrix );', 'reflectVec = boxProject( transformDirectionByInverseViewMatrix( reflectVec, viewMatrix ) );');
// 타일: 줄눈을 화소 크기에 맞춰 직접 그려 멀리서도 물결무늬가 생기지 않고, 장마다 무늬 위치와 톤을 조금씩 달리한다
const tileMap = `
  float tRow = floor( vTM.y / uTile.y ), tOff = mod( tRow, 2. ) < .5 ? uTile.w * uTile.x : 0., tCol = floor( ( vTM.x + tOff ) / uTile.x );
  vec2 tH = fract( sin( vec2( dot( vec2( tRow, tCol ), vec2( 127.1, 311.7 ) ), dot( vec2( tRow, tCol ), vec2( 269.5, 183.3 ) ) ) ) * 43758.5453 );
  vec2 tP = vec2( vTM.x + tOff - tCol * uTile.x, vTM.y - tRow * uTile.y ), tE = min( tP, uTile.xy - tP ), tF = max( fwidth( vTM ), vec2( 1e-5 ) );
  vec2 tC = max( min( tE + tF * .5, vec2( uTile.z * .5 ) ) - max( tE - tF * .5, vec2( - uTile.z * .5 ) ), 0. ) / tF;
  vec4 sampledDiffuseColor = textureGrad( map, vMapUv + tH, dFdx( vMapUv ), dFdy( vMapUv ) ); sampledDiffuseColor.rgb *= 1. + ( tH.x - .5 ) * .045;
  diffuseColor.rgb *= mix( sampledDiffuseColor.rgb, uJoint, clamp( max( tC.x, tC.y ), 0., 1. ) );`;
const nrmTile = C.normal_fragment_maps.split('texture2D( normalMap, vNormalMapUv )').join('textureGrad( normalMap, vNormalMapUv + tH, dFdx( vNormalMapUv ), dFdy( vNormalMapUv ) )'); need(nrmTile, 'vNormalMapUv + tH', '');
const mainWin = {}; for (const k in SPACE) mainWin[k] = { value: T(...SPACE[k].win) };
function patch(m, l2, space, d, top, min) {
  const S = SPACE[space], [x0, x1, y0, y1, h] = S.box, tile = d.tile, rel = m.normalMap ? (d.rel ?? 1).toFixed(2) : 0, soft = m.userData.cloth ? '2.2' : '0.'; // 얇은 천은 조명 얼룩이 도드라져 살짝 뭉갠다
  m.onBeforeCompile = (s) => {
    Object.assign(s.uniforms, { uMix: S.fixed ? { value: 1 } : uMix, uPlan, uTop: { value: top }, uMin: { value: min }, uLight2: { value: l2 }, uLo: { value: T(x0, y1, 0) }, uHi: { value: T(x1, y0, h) }, uEnvPos: { value: T(...S.env) }, uEve: { value: new THREE.Vector3(...(S.eve ?? [1, 1, 1])) }, uWin: mainWin[space] });
    if (tile) Object.assign(s.uniforms, { uTile: { value: new THREE.Vector4(tile[0], tile[1], tile[2], tile[4]) }, uJoint: { value: new THREE.Color(tile[3]) } });
    s.vertexShader = 'varying vec3 vWP; varying vec2 vTM;\n' + need(s.vertexShader, '#include <project_vertex>', '#include <project_vertex>\nvWP = ( modelMatrix * vec4( transformed, 1. ) ).xyz; vTM = vec2( uv.x, 1. - uv.y );');
    s.fragmentShader = need(need(s.fragmentShader, '#include <lights_fragment_maps>', fragMaps), '#include <envmap_physical_pars_fragment>', `
      vec3 boxProject( vec3 d ) {
        if ( any( lessThan( vWP, uLo - .03 ) ) || any( greaterThan( vWP, uHi + .03 ) ) ) return d;
        vec3 t = max( ( uHi - vWP ) / d, ( uLo - vWP ) / d ); return vWP + d * min( min( t.x, t.y ), t.z ) - uEnvPos;
      }\n` + envPars);
    if (tile) { s.fragmentShader = need(s.fragmentShader, '#include <map_fragment>', tileMap); if (rel) s.fragmentShader = need(s.fragmentShader, '#include <normal_fragment_maps>', nrmTile); }
    s.fragmentShader = `#define LMBIAS ${soft}\n${rel ? `#define RELIEF ${rel}\n` : ''}varying vec3 vWP; varying vec2 vTM; uniform float uMix, uTop, uPlan, uMin; uniform vec3 uLo, uHi, uEnvPos, uWin, uJoint, uEve; uniform vec4 uTile; uniform sampler2D uLight2;\n` + s.fragmentShader;
  };
  m.customProgramCacheKey = () => `lm5${tile ? 't' : ''}${rel}_${soft}`;
}
const made = {}, glow = [];
const CLOTH = { curtain: .9, sheer: .86 }, BOTH = new Set(['leaf', 'leaf2', 'blind', 'curtain', 'lampshade', 'sheer', 'shade', 'drape', 'drapeb', 'linen', 'kprint', 'bear', 'krug']);
// 스스로 빛나는 것: [낮, 저녁] 밝기. 욕실은 늘 불이 켜져 있다
const GLOW = { led: ['#fff1dc', 0, 2.6], lampshade: ['#ffdcae', 0, .75], screen: ['#7f8b93', .1, .35], panel: ['#fff4e6', 0, 1.25], glowstrip: ['#ffe6c4', 1.0, 2.2], sheer: ['#f4f8f6', .55, 0], shade: ['#f6f4ea', .3, 0] };
function material(name, atlas, space) {
  const k = name + atlas; if (made[k]) return made[k];
  const d = MATS[name]; let m;
  if (!d) throw new Error('재질 없음: ' + name);
  if (d.unlit) { m = new THREE.MeshBasicMaterial({ map: tex(d), color: '#b9b9b9' }); return (made[k] = m); }
  m = new THREE.MeshStandardMaterial({ color: SPACE[space].tint?.[name] ?? d.color, roughness: d.rough ?? .5, metalness: d.metal ?? 0, map: d.tex ? tex(d) : null, lightMap: LM[atlas][0], lightMapIntensity: RANGE * Math.PI * (SPACE[space].gain ?? 1), dithering: true });
  if (d.nrm && !small) { m.normalMap = tex(d, d.nrm, true); m.normalScale.set(1, -1); }
  m.envMapIntensity = d.env ?? .85; m.userData.space = space;
  m.userData.cloth = ['drape', 'drapeb', 'sheer', 'curtain', 'shade'].includes(name);
  if (BOTH.has(name)) m.side = THREE.DoubleSide;
  if (CLOTH[name]) { m.transparent = true; m.opacity = CLOTH[name]; }
  const g = GLOW[name]; if (g) { m.emissive.set(g[0]); const on = SPACE[space].fixed; m.userData.bulb = name === 'led'; glow.push([m, on ? g[2] : name === 'led' && space === 'bed-a' ? 1.3 : g[1], g[2]]); }
  if (name === 'mirror') m.visible = false; // 실제 반사는 Reflector 가 맡는다
  patch(m, LM[atlas][1], space, d, atlas === 'shell' ? 0 : 1.7, { thresh: 1.5, line: .8, linen: 1.5, kprint: .9, drape: .7, drapeb: .7, sheer: .7 }[name] ?? 0); return (made[k] = m);
}
const glassMat = new THREE.MeshStandardMaterial({ color: '#dfe9e6', roughness: .03, metalness: 0, transparent: true, opacity: .10, side: THREE.DoubleSide, depthWrite: false, envMapIntensity: 1 });
const winMat = new THREE.MeshStandardMaterial({ color: '#ffffff', roughness: .03, transparent: true, opacity: .05, depthWrite: false, envMapIntensity: .8, side: THREE.DoubleSide });
const bg = {
  bg_forest: { t: 'forest', day: new THREE.Color(1.5, 1.5, 1.46), eve: new THREE.Color(.085, .115, .185) },
  bg_kitchen: { t: 'forest_k', day: new THREE.Color(1.7, 1.75, 1.7), eve: new THREE.Color(.085, .115, .185) },
  bg_foyer: { day: new THREE.Color(1.1, 1.13, 1.15), eve: new THREE.Color(.16, .2, .3) },
};
for (const b of Object.values(bg)) {
  let t = null; if (b.t) { t = texL.load(`tex/${b.t}.webp`); t.flipY = false; t.wrapS = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; }
  b.m = new THREE.MeshBasicMaterial({ map: t, side: THREE.DoubleSide }); b.m.color.copy(b.day);
}

// ── 장면 ────────────────────────────────────────────────────
const rooms = {}; for (const k in SPACE) { rooms[k] = { group: new THREE.Group(), pick: [], ceil: [], env: [], state: 'none' }; scene.add(rooms[k].group); }
const outside = new THREE.Group(); scene.add(outside);
const gltf = (man) => new GLTFLoader(man).setMeshoptDecoder(MeshoptDecoder);
// 거울 면(평면 하나)을 골라 실제 반사 면으로 바꾼다
function addMirror(q, group) {
  const p = q.geometry.attributes.position, n = new THREE.Vector3().fromBufferAttribute(q.geometry.attributes.normal, 0).transformDirection(q.matrixWorld), v = new THREE.Vector3(), b = new THREE.Box3(), a = [];
  for (let i = 0; i < p.count; i++) { v.fromBufferAttribute(p, i).applyMatrix4(q.matrixWorld); a.push(v.clone()); b.expandByPoint(v); }
  const c = b.getCenter(new THREE.Vector3()), rot = new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0, 0, 1), n), inv = rot.clone().invert(), g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(a.flatMap((w) => w.sub(c).applyQuaternion(inv).toArray()), 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(new Float32Array(p.count * 2), 2)); g.setIndex(q.geometry.index.clone());
  const r = new Reflector(g, { textureWidth: 512, textureHeight: 512, clipBias: .002, color: 0xb9bcba }); r.position.copy(c).addScaledVector(n, .002); r.quaternion.copy(rot); group.add(r); sizeMirror(r); return r;
}
const mirrors = [];
// 반사는 화면 전체를 다시 그린 것이라 화면 해상도와 같아야 계단이 안 생긴다
function sizeMirror(r) { const s = renderer.getDrawingBufferSize(new THREE.Vector2()), k = Math.min(1, 2048 / Math.max(s.x, s.y)); r.getRenderTarget().setSize(Math.max(1, Math.round(s.x * k)), Math.max(1, Math.round(s.y * k))); }
function take(space, g, atlasOf) {
  const R = rooms[space]; g.updateMatrixWorld(true);
  for (const o of [...g.children]) {
    const n = o.name; let door = /^d[1-5]r?$/.test(n) ? DOORS[n.slice(0, 2)] : n === 'door' || n === 'door_glass' ? DOORS.glass : null;
    o.traverse((q) => {
      if (!q.isMesh) return; const mn = q.material.name;
      if (n.startsWith('bg_')) { q.material = bg[n].m; return; }
      if (mn.startsWith('glass') || mn === 'vaseglass') { q.material = mn === 'glass' ? winMat : glassMat; q.renderOrder = 2; }
      else { if (mn === 'mirror') mirrors.push(addMirror(q, R.group)); q.material = material(mn, atlasOf(n), space); if (CLOTH[mn]) q.renderOrder = 1; }
      q.userData.floor = ['floor', 'bfloor', 'rug', 'krug', 'bear', 'gtile', 'thresh', 'btile', 'groutl'].includes(mn); q.userData.door = door; if (!mn.startsWith('glass') || door) R.pick.push(q);
    });
    if (n.startsWith('bg_')) outside.add(o); else if (n === 'cap') { rooms.cap = o; o.visible = false; scene.add(o); }
    else if (door) { const s = (door.sides[space] ??= new THREE.Group()); s.rotation.y = 0; s.position.copy(door.pivot.position); o.position.sub(s.position); s.add(o); R.group.add(s); }
    else { R.group.add(o); if (n === 'ceilfix' || n.endsWith('_ceil')) R.ceil.push(o); }
  }
}
gltf(manager).load('room.glb', ({ scene: g }) => take('main', g, (n) => (n === 'shell' ? 'shell' : 'items')));

// ── 환경 반사: 완성된 방을 한 번 찍어 반사용으로 쓴다 ────────
function captureEnv(space) {
  const pm = new THREE.PMREMGenerator(renderer), tm = renderer.toneMapping, R = rooms[space], vis = Object.values(rooms).filter((r) => r.group).map((r) => [r.group, r.group.visible]), v0 = uMix.value, p0 = uPlan.value; renderer.toneMapping = THREE.NoToneMapping; uPlan.value = 0;
  for (const [g] of vis) g.visible = g === R.group; for (const m of mirrors) m.visible = false; const out = outside.visible; outside.visible = true;
  spark = 22; for (const m of SPACE[space].fixed ? [0] : [0, 1]) {
    setLight(m); const rt = new THREE.WebGLCubeRenderTarget(256, { type: THREE.HalfFloatType }), cc = new THREE.CubeCamera(.05, 60, rt); cc.position.copy(T(...SPACE[space].env)); scene.add(cc); cc.update(renderer, scene); scene.remove(cc);
    R.env[m] = pm.fromCubemap(rt.texture).texture; rt.dispose();
  }
  if (SPACE[space].fixed) R.env[1] = R.env[0];
  spark = 1; pm.dispose(); renderer.toneMapping = tm; uPlan.value = p0; outside.visible = out; for (const m of mirrors) m.visible = true; for (const [g, v] of vis) g.visible = v; setLight(v0);
}
function useEnv(i) { for (const m of [...Object.values(made), glassMat, winMat]) { const e = rooms[m.userData.space ?? 'main'].env[i]; if (m.isMeshStandardMaterial && e && m.envMap !== e) { const f = !m.envMap; m.envMap = e; if (f) m.needsUpdate = true; } } }
let spark = 1; // 반사를 찍을 때만 전구를 실제처럼 밝게 해 금속·도기에 하이라이트가 맺히게 한다
function setLight(v) {
  uMix.value = v; for (const [m, a, b] of glow) m.emissiveIntensity = (a + (b - a) * v) * (m.userData.bulb ? spark : 1);
  for (const b of Object.values(bg)) b.m.color.lerpColors(b.day, b.eve, v);
  useEnv(v > .5 ? 1 : 0);
}

// ── 방은 첫 화면이 뜬 뒤에 하나씩 불러온다 ──────────────────
function loadRoom(k) {
  const R = rooms[k]; if (R.promise) return R.promise;
  return (R.promise = new Promise((ok, no) => {
    const man = new THREE.LoadingManager(); let g; R.state = 'loading';
    man.onError = (u) => { console.error('load fail', u); no(new Error(u)); };
    man.onLoad = () => { if (!g || R.state !== 'loading') return; R.state = 'env'; captureEnv(k); setLight(uMix.value); R.group.visible = true; renderer.compile(R.group, camera, scene); R.state = 'ready'; updateVis(); dirty = 3; ok(); };
    gltf(man).load(`${k}.glb`, (r) => {
      g = r.scene; const keep = texL; texL = new THREE.TextureLoader(man); const s = SPACE[k].fixed ? (small ? 768 : 1536) : small ? 1024 : 2048;
      if (SPACE[k].fixed) { const t = lmTex(k, s); LM[k] = [t, t]; } else LM[k] = [lmTex(k + '_day', s), lmTex(k + '_evening', s)];
      try { take(k, g, () => k); } catch (e) { no(e); } finally { texL = keep; }
    });
  }).catch((e) => { R.promise = null; R.state = 'fail'; throw e; }));
}
// 지금 자리에서 열린 문으로 이어진 방만 그린다
let shown = null; // 사진 비교 때는 보여 줄 방을 직접 정한다
function updateVis() {
  let s; if (mode === 'plan' || flying) s = new Set(Object.keys(SPACE)); else if (shown) s = new Set(shown); else { s = new Set([zoneAt(st.x, st.y)]); for (let i = 0; i < 3; i++) for (const d of Object.values(DOORS)) if (d.v > 0 || d.open) for (const [a, b] of [d.ab, [...d.ab].reverse()]) if (s.has(a)) s.add(b); }
  for (const k in SPACE) rooms[k].group.visible = s.has(k) && (k === 'main' || rooms[k].state === 'ready');
  outside.visible = !inPlan && [...s].some((k) => !SPACE[k].fixed); // 창 없는 욕실만 보일 때 문틈으로 바깥 풍경이 새지 않게
}

// ── 카메라 상태 ─────────────────────────────────────────────
const rad = Math.PI / 180;
const st = { x: 5.9, y: 2.75, z: EYE, yaw: 184 * rad, pitch: -.04, roll: 0, f: .8, ox: 0, oy: 0, near: .05, ex: 1 };
let mode = 'walk', photo = null, tw = null, flying = false, vw = 1, vh = 1, dirty = 3, light = { v: 0, to: 0 };
const orbit = { yaw: -101 * rad, pitch: -58 * rad, d: 24 };
const freeF = (z = zoneAt(st.x, st.y)) => .5 / Math.tan((vw / vh > 1 ? 31 : 38) * rad + (SPACE[z].fixed ? 9 * rad : 0)); // 좁은 욕실은 화각을 넓힌다
const basis = (s) => { const cy = Math.cos(s.yaw), sy = Math.sin(s.yaw), cp = Math.cos(s.pitch), sp = Math.sin(s.pitch); const F = [cy * cp, sy * cp, sp], R = [sy, -cy, 0], U = [-cy * sp, -sy * sp, cp]; const c = Math.cos(s.roll), r = Math.sin(s.roll); return { F, R: R.map((v, i) => v * c - U[i] * r), U: R.map((v, i) => v * r + U[i] * c) }; };
const M4 = new THREE.Matrix4();
const exposure = () => st.ex * (1 - .2 * uMix.value); // 저녁은 눈이 어둠에 적응한 만큼만 낮춘다
function applyCam() {
  const { F, R, U } = basis(st); M4.makeBasis(T(...R), T(...U), T(...F).negate()); camera.quaternion.setFromRotationMatrix(M4); camera.position.copy(T(st.x, st.y, st.z));
  const f = st.f * vh, px = vw / 2 + st.ox * vh, py = vh / 2 + st.oy * vh, n = st.near; camera.near = n; camera.far = 80;
  camera.projectionMatrix.makePerspective(-px / f * n, (vw - px) / f * n, py / f * n, -(vh - py) / f * n, n, 80); camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
}
camera.updateProjectionMatrix = () => {};
function go(to, dur = 1300, done) {
  const a = { ...st }, b = { ...st, ...to }; let d = b.yaw - a.yaw; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; b.yaw = a.yaw + d;
  if (reduce) dur = 1; tw = { a, b, t: 0, dur, done };
}
const orbitPose = () => { const c = [5.35, 2.55, .2], d = orbit.d * (vw < vh ? 2.15 : Math.max(1, 1.5 / (vw / vh))), cp = Math.cos(orbit.pitch); return { x: c[0] - Math.cos(orbit.yaw) * cp * d, y: c[1] - Math.sin(orbit.yaw) * cp * d, z: c[2] - Math.sin(orbit.pitch) * d, yaw: orbit.yaw, pitch: orbit.pitch, roll: 0, f: .5 / Math.tan(17 * rad), ox: 0, oy: vw > 1080 ? -.055 : -.09, near: .5, ex: 1 }; };

// ── 걸을 수 있는 범위와 길 찾기 ─────────────────────────────
const { x: GX, y: GY, s: GS, w: GW, h: GH } = WALK; const grid = new Uint8Array(GW * GH);
{ let i = 0; for (const t of WALK.g.split(',')) { const n = parseInt(t.slice(1), 36); grid.fill(+t[0], i, i + n); i += n; } }
const cell = (x, y) => { const i = Math.floor((x - GX) / GS), j = Math.floor((y - GY) / GS); return i < 0 || j < 0 || i >= GW || j >= GH ? -1 : j * GW + i; };
const free = (x, y) => { const c = cell(x, y); return c >= 0 && grid[c] > 0; };
const shutDoor = (x, y) => Object.values(DOORS).find((d) => !d.open && inR(d.z, x, y));
const canStand = (x, y) => free(x, y) && !shutDoor(x, y);
const at = (c) => [GX + (c % GW + .5) * GS, GY + (Math.floor(c / GW) + .5) * GS];
function nearest(x, y, zone, shut) { let b = [5.6, 2.4], bd = 1e9; for (let c = 0; c < grid.length; c++) { if (!grid[c]) continue; const p = at(c), d = (p[0] - x) ** 2 + (p[1] - y) ** 2; if (d < bd && (!zone || zoneAt(...p) === zone) && (shut || !shutDoor(...p))) { bd = d; b = p; } } return b; }
const sight = (a, b) => { const n = Math.ceil(Math.hypot(b[0] - a[0], b[1] - a[1]) / (GS * .5)); for (let i = 1; i < n; i++) if (!free(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)) return false; return true; };
function route(a, b) {
  const s = cell(...a), g = cell(...b), D = new Float32Array(GW * GH).fill(1e9), from = new Int32Array(GW * GH), B = [[s]]; D[s] = 0; // 거리 구간별 바구니로 도는 다익스트라
  for (let q = 0; q < B.length && D[g] > 1e8; q++) for (const c of B[q] ?? []) {
    if (Math.floor(D[c]) !== q) continue;
    for (const [dx, dy, w] of [[1, 0, 1], [-1, 0, 1], [0, 1, 1], [0, -1, 1], [1, 1, 1.414], [1, -1, 1.414], [-1, 1, 1.414], [-1, -1, 1.414]]) { const n = c + dx + dy * GW, d = D[c] + w; if (grid[n] && d < D[n] - 1e-3) { D[n] = d; from[n] = c; (B[Math.floor(d)] ??= []).push(n); } }
  }
  if (D[g] > 1e8) return null; const P = [b]; for (let c = from[g]; c !== s && P.length < 5000; c = from[c]) P.push(at(c)); P.push(a); P.reverse();
  const Q = [a]; for (let i = 0; i < P.length - 1;) { let j = P.length - 1; while (j > i + 1 && !sight(P[i], P[j])) j--; Q.push(P[j]); i = j; }
  let L = Q; for (let k = 0; k < 2 && L.length > 2; k++) { const N = [L[0]]; for (let i = 0; i < L.length - 1; i++) { const [p, q] = [L[i], L[i + 1]], m = (t) => [p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t]; if (i) N.push(m(.22)); if (i < L.length - 2) N.push(m(.78)); } N.push(L.at(-1)); L = N; }
  const S = [0]; for (let i = 1; i < L.length; i++) S.push(S[i - 1] + Math.hypot(L[i][0] - L[i - 1][0], L[i][1] - L[i - 1][1])); return { L, S, len: S.at(-1), bends: Q.length - 2 };
}
const along = (r, s) => { s = clamp(s, 0, r.len); let i = 1; while (i < r.S.length - 1 && r.S[i] < s) i++; const t = (s - r.S[i - 1]) / Math.max(1e-6, r.S[i] - r.S[i - 1]); return [0, 1].map((k) => r.L[i - 1][k] + (r.L[i][k] - r.L[i - 1][k]) * t); };
// 길을 따라 걷는다. 지나는 문은 다가가면 열리고, 아직 안 온 방은 먼저 불러온다
let walkId = 0;
async function walkTo(x, y, end) {
  if (!free(x, y)) [x, y] = nearest(x, y, zoneAt(x, y), true); const id = ++walkId, a = free(st.x, st.y) ? [st.x, st.y] : nearest(st.x, st.y, zoneAt(st.x, st.y)), r = route(a, [x, y]); if (!r) return;
  const pass = []; for (let s = 0; s <= r.len; s += .05) { const p = along(r, s); for (const d of Object.values(DOORS)) if (inR(d.z, ...p) && !pass.some((q) => q.d === d)) pass.push({ d, s }); }
  if (!(await needRooms(pass.flatMap((p) => p.d.ab))) || id !== walkId) return;
  for (const p of pass) p.d.auto ??= !p.d.open;
  const to = { z: EYE, roll: 0, f: freeF(zoneAt(x, y)), ox: 0, oy: 0, near: .05, ex: 1, pitch: end?.pitch ?? (r.bends ? -.05 : st.pitch) };
  if (reduce) { for (const p of pass) toggleDoor(p.d, true); return go({ ...to, x, y, yaw: end?.yaw ?? st.yaw }, 1); }
  tw = { a: { ...st }, b: to, t: 0, dur: Math.min(5200, 420 + 520 * r.len), r, pass, turn: r.bends > 0 || pass.length > 0 || !!end, end: end?.yaw };
}
async function needRooms(list) {
  const L = [...new Set(list)].filter((k) => k !== 'main' && rooms[k].state !== 'ready'); if (!L.length) return true;
  say(`${SPACE[L.at(-1)].t} 공간을 불러오고 있어요`); try { await Promise.all(L.map(loadRoom)); hideHint(); return true; } catch { say('공간을 불러오지 못했어요. 잠시 후 다시 눌러 주세요.', 4000); return false; }
}

// ── 입력 ────────────────────────────────────────────────────
const ray = new THREE.Raycaster(), ptr = new THREE.Vector2(); ray.firstHitOnly = true;
const ring = new THREE.Mesh(new THREE.RingGeometry(.13, .165, 48).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ color: '#171717', transparent: true, opacity: .5, depthWrite: false })); ring.visible = false; ring.renderOrder = 3; scene.add(ring);
function hit(e) { const r = canvas.getBoundingClientRect(); ptr.set((e.clientX - r.left) / r.width * 2 - 1, -(e.clientY - r.top) / r.height * 2 + 1); ray.setFromCamera(ptr, camera); const L = []; for (const k in SPACE) if (rooms[k].group.visible) L.push(...(mode === 'plan' ? rooms[k].pick.filter((q) => !rooms[k].ceil.some((c) => c === q || c === q.parent)) : rooms[k].pick)); return ray.intersectObjects(L, false)[0]; }
const isDoor = (h) => h?.object.userData.door ?? null;
const ptrs = new Map(); let moved = 0, pinch = 0;
canvas.addEventListener('pointerdown', (e) => { canvas.setPointerCapture(e.pointerId); ptrs.set(e.pointerId, [e.clientX, e.clientY]); moved = 0; if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; pinch = Math.hypot(a[0] - b[0], a[1] - b[1]); } canvas.focus({ preventScroll: true }); });
canvas.addEventListener('pointermove', (e) => {
  const p = ptrs.get(e.pointerId);
  if (!p) { if (e.pointerType === 'mouse' && !tw && ready) { const h = hit(e); const d = isDoor(h); const ok = h?.object.userData.floor && h.point.y < .08 && free(h.point.x, -h.point.z); ring.visible = !!ok; if (ok) ring.position.copy(h.point).setY(h.point.y + .008); canvas.style.cursor = ok || d ? 'pointer' : 'grab'; dirty = 2; } return; }
  const dx = e.clientX - p[0], dy = e.clientY - p[1]; p[0] = e.clientX; p[1] = e.clientY; moved += Math.abs(dx) + Math.abs(dy); if (moved < 5) return; ring.visible = false; canvas.style.cursor = 'grabbing';
  if (ptrs.size === 2) { const [a, b] = [...ptrs.values()]; const d = Math.hypot(a[0] - b[0], a[1] - b[1]); zoom((d - pinch) * 3); pinch = d; return; }
  if (tw) return;
  if (mode === 'plan') { orbit.yaw -= dx * .006; orbit.pitch = clamp(orbit.pitch - dy * .005, -88 * rad, -18 * rad); Object.assign(st, orbitPose()); }
  else { const k = 1 / (st.f * vh); st.yaw += dx * k; st.pitch = clamp(st.pitch + dy * k, -1.2, 1.2); }
  dirty = 3; hideHint();
});
const up = (e) => {
  const was = ptrs.delete(e.pointerId); canvas.style.cursor = 'grab'; if (!was || moved >= 5 || tw || !ready || e.type === 'pointercancel') return;
  const h = hit(e); if (!h) return; if (isDoor(h) && mode === 'walk') return useDoor(isDoor(h));
  const x = h.point.x, y = -h.point.z; hideHint();
  if (mode === 'plan') { const [nx, ny] = canStand(x, y) ? [x, y] : nearest(x, y, zoneAt(x, y)); setMode('walk', { x: nx, y: ny, z: EYE, yaw: orbit.yaw, pitch: -.05 }); }
  else if (h.object.userData.floor && h.point.y < .08 && free(x, y)) { ring.visible = false; walkTo(x, y); }
};
canvas.addEventListener('pointerup', up); canvas.addEventListener('pointercancel', up); canvas.addEventListener('pointerleave', () => { ring.visible = false; dirty = 2; });
function zoom(a) { if (mode === 'plan') { orbit.d = clamp(orbit.d * Math.exp(-a * .0012), 7, 32); if (!tw) Object.assign(st, orbitPose()); } else if (!tw) step(a * .0022, 0); dirty = 3; }
canvas.addEventListener('wheel', (e) => { e.preventDefault(); zoom(-e.deltaY); }, { passive: false });
function step(fw, sd) { const c = Math.cos(st.yaw), s = Math.sin(st.yaw), dx = c * fw + s * sd, dy = s * fw - c * sd; const d = free(st.x + dx, st.y + dy) && shutDoor(st.x + dx, st.y + dy); if (d) { d.auto = true; needRooms(d.ab).then((ok) => ok && toggleDoor(d, true)); return; } if (canStand(st.x + dx, st.y + dy)) { st.x += dx; st.y += dy; } else if (canStand(st.x + dx, st.y)) st.x += dx; else if (canStand(st.x, st.y + dy)) st.y += dy; else if (!canStand(st.x, st.y)) { const n = nearest(st.x, st.y); st.x += (n[0] - st.x) * .1; st.y += (n[1] - st.y) * .1; } dirty = 3; }
const keys = new Set(); const KM = { KeyW: 'f', ArrowUp: 'f', KeyS: 'b', ArrowDown: 'b', KeyA: 'l', KeyD: 'r', ArrowLeft: 'tl', ArrowRight: 'tr', KeyQ: 'tl', KeyE: 'tr' };
addEventListener('keydown', (e) => { if (e.metaKey || e.ctrlKey || e.altKey) return; if (e.code === 'Escape' && photo) return closePhoto(); const inUi = e.target.closest?.('button,a,input'); const k = KM[e.code]; if (k && mode === 'walk' && !photo && !(inUi && e.code.startsWith('Arrow'))) { keys.add(k); e.preventDefault(); hideHint(); } });
addEventListener('keyup', (e) => keys.delete(KM[e.code])); addEventListener('blur', () => keys.clear());

// ── UI ──────────────────────────────────────────────────────
const press = (el, on) => el.setAttribute('aria-pressed', on);
let hintT; function hideHint() { clearTimeout(hintT); $('#hint').classList.add('off'); }
function say(t, ms) { $('#hint').textContent = t; $('#hint').classList.remove('off'); clearTimeout(hintT); if (ms) hintT = setTimeout(hideHint, ms); }
let inPlan = false;
function planLook(on) { inPlan = on; for (const k in SPACE) for (const c of rooms[k].ceil) c.visible = !on; if (rooms.cap) rooms.cap.visible = on; uPlan.value = on ? 1.25 : 0; scene.background = on ? BACK.plan : BACK.walk; }
function setMode(m, pose) {
  walkId++;
  if (photo) closePhoto(true); mode = m; press($('#m-walk'), m === 'walk'); press($('#m-plan'), m === 'plan'); document.body.dataset.mode = m; const plan = m === 'plan';
  const swap = () => { flying = false; planLook(plan); updateVis(); };
  flying = true; if (plan) { swap(); shutAll(); if (Object.values(rooms).some((r) => r.group && r.state !== 'ready' && r !== rooms.main)) loadAll(); Object.assign(orbit, vw < vh ? { yaw: 170 * rad, pitch: -60 * rad, d: 24 } : { yaw: -101 * rad, pitch: -58 * rad, d: 24 }); say('드래그해서 돌려 보고, 바닥을 누르면 그 자리로 들어가요', 7000); go(orbitPose(), 1500); }
  else { const p = pose ?? room('living'); shutAll(); go({ roll: 0, f: freeF(zoneAt(p.x, p.y)), ox: 0, oy: 0, near: .05, ex: 1, ...p }, 1400, swap); if (st.z < 2.2) swap(); }
}
const ROOMS = {
  living: { x: 5.7, y: 2.3, yaw: 181, pitch: -.05 }, kitchen: { x: 4.3, y: 2.72, yaw: -6, pitch: -.05 }, foyer: { x: 4.35, y: 1.62, yaw: -15, pitch: -.06 },
  'bed-a': { x: 4.2, y: 4.62, yaw: 146, pitch: -.1 }, 'bed-b': { x: 4.1, y: -.72, yaw: 204, pitch: -.1 }, 'bed-c': { x: 6.95, y: 5.0, yaw: 30, pitch: -.1 },
  'bath-a': { x: 5.08, y: -1.36, yaw: -50, pitch: -.24 }, 'bath-b': { x: 5.3, y: 6.3, yaw: 74, pitch: -.2 },
};
const room = (k) => ({ z: EYE, ...ROOMS[k], yaw: ROOMS[k].yaw * rad, pitch: ROOMS[k].pitch - (vw < vh ? .1 : 0) });
function setEvening(on) { light.to = on ? 1 : 0; press($('#l-day'), !on); press($('#l-eve'), on); document.body.dataset.light = on ? 'evening' : 'day'; }
function toggleDoor(d, v = !d.open) { d.open = v; if (!v) d.auto = undefined; dirty = 3; }
const shutAll = () => { for (const d of Object.values(DOORS)) toggleDoor(d, false); };
async function useDoor(d) { d.auto = false; if (!d.open && !(await needRooms(d.ab))) return; toggleDoor(d); }
let zone = 'main', lit = '';
function showZone() { // 지금 있는 공간을 버튼에 표시하고, 사진 띠도 그 공간 것부터 보이게 민다
  const z = mode === 'plan' ? null : zoneAt(st.x, st.y), btn = z !== 'main' ? z : st.x > 6.2 && st.y < 1.4 ? 'foyer' : st.x > 6.2 ? 'kitchen' : 'living'; if (btn === lit) return; lit = btn; const moved = z !== zone; zone = z;
  for (const b of document.querySelectorAll('[data-room]')) { if (b.dataset.room === btn) { b.setAttribute('aria-current', 'true'); b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: reduce ? 'auto' : 'smooth' }); } else b.removeAttribute('aria-current'); }
  if (z && moved && !photo) { const p = PHOTOS.find((q) => (q.z ?? 'main') === z); if (p) strip.scrollTo({ left: p.b.offsetLeft - strip.offsetLeft - 3, behavior: reduce ? 'auto' : 'smooth' }); }
}
// 벽을 뚫고 날아가지 않도록, 다른 방으로 바로 옮길 때는 화면을 짧게 어둡게 했다가 연다
const fade = (on) => new Promise((ok) => { canvas.style.transition = reduce ? 'none' : 'opacity .22s'; canvas.style.opacity = on ? 0 : 1; setTimeout(ok, reduce ? 0 : 230); });
async function visit(k) {
  hideHint(); const p = room(k), z = SPACE[k] ? k : 'main'; if (k === 'foyer') { DOORS.glass.auto = false; toggleDoor(DOORS.glass, true); say('유리문을 누르면 여닫을 수 있어요', 4500); }
  if (!(await needRooms(z === 'bath-b' ? ['bed-a', z] : [z]))) return; if (mode === 'plan') return setMode('walk', p); if (photo) closePhoto(true); walkTo(p.x, p.y, p);
}
function loadAll() { ['bed-a', 'bath-b', 'bath-a', 'bed-b', 'bed-c'].reduce((q, k) => q.then(() => loadRoom(k)).then(() => new Promise((r) => setTimeout(r, 60))).catch(() => {}), Promise.resolve()); }
$('#m-walk').onclick = () => mode !== 'walk' && setMode('walk'); $('#m-plan').onclick = () => mode !== 'plan' && setMode('plan');
$('#l-day').onclick = () => setEvening(false); $('#l-eve').onclick = () => setEvening(true);
for (const b of document.querySelectorAll('[data-room]')) b.onclick = () => visit(b.dataset.room);

// 실제 사진 비교
const PH = '/images/projects/06-pangyo/';
// ex: 촬영 노출이 사진마다 달라, 비교할 때만 3D 밝기를 사진의 중간값에 맞춘 배율
const PHOTOS = [
  { id: 'living-01', ex: 0.75, src: 'living/06-pangyo-living-01', t: '거실 소파 벽', eve: 1 },
  { id: 'hero-after', ex: 0.38, src: 'living/before-after/06-pangyo-hero-after', t: '거실 정면', near: .32 },
  { id: 'living-17', ex: 0.42, src: 'living/06-pangyo-living-17', t: '주방에서 본 거실' },
  { id: 'living-03', ex: 0.57, src: 'living/06-pangyo-living-03', t: '싱크대와 TV 벽' },
  { id: 'entrance-05', ex: 0.5, src: 'entrance/06-pangyo-entrance-05', t: '유리 중문', eve: 1, note: '거실 불을 끄고 촬영' },
  { id: 'kitchen-01', ex: 0.98, src: 'kitchen/06-pangyo-kitchen-01', t: '주방', note: '가구 들이기 전 촬영' },
  { id: 'bed-a-hero-after', ex: 0.89, z: 'bed-a', src: 'bed-a/before-after/06-pangyo-bed-a-hero-after', t: '침실 A' },
  { id: 'bed-a-05', ex: 1.05, z: 'bed-a', hide: 'd1', src: 'bed-a/06-pangyo-bed-a-05', t: '침실 A 저녁', eve: 1 },
  { id: 'bed-a-01', ex: 0.9, z: 'bed-a', src: 'bed-a/06-pangyo-bed-a-01', t: '침실 A 붙박이장', note: '가구 들이기 전 촬영' },
  { id: 'bed-a-02', ex: 0.96, z: 'bed-a', src: 'bed-a/06-pangyo-bed-a-02', t: '침실 A 창가에서', note: '가구 들이기 전 촬영' },
  { id: 'bath-b-hero-after', ex: 0.93, z: 'bath-b', show: ['bath-b'], open: ['d5'], src: 'bath-b/before-after/06-pangyo-bath-b-hero-after', t: '욕실 B' },
  { id: 'bath-b-02', ex: 0.82, z: 'bath-b', src: 'bath-b/06-pangyo-bath-b-02', t: '욕실 B 샤워' },
  { id: 'bed-b-01', ex: 0.8, z: 'bed-b', src: 'bed-b/06-pangyo-bed-b-01', t: '침실 B' },
  { id: 'bed-b-02', ex: 1.17, z: 'bed-b', src: 'bed-b/06-pangyo-bed-b-02', t: '침실 B 창가' },
  { id: 'bed-c-hero-after', ex: 0.67, z: 'bed-c', src: 'bed-c/before-after/06-pangyo-bed-c-hero-after', t: '침실 C' },
  { id: 'bed-c-01', ex: 0.81, z: 'bed-c', hide: 'd2', src: 'bed-c/06-pangyo-bed-c-01', t: '침실 C 문가에서' },
  { id: 'bed-c-02', ex: 0.84, z: 'bed-c', src: 'bed-c/06-pangyo-bed-c-02', t: '침실 C 창가에서' },
  { id: 'bath-a-hero-after', ex: 0.85, z: 'bath-a', show: ['bath-a'], hide: 'd4', near: .74, src: 'bath-a/before-after/06-pangyo-bath-a-hero-after', t: '욕실 A' },
  { id: 'bath-a-01', ex: 0.62, z: 'bath-a', src: 'bath-a/06-pangyo-bath-a-01', t: '욕실 A 세면대' },
];
const strip = $('#photos');
for (const p of PHOTOS) { const b = document.createElement('button'); b.type = 'button'; b.className = 'ph'; b.setAttribute('aria-pressed', 'false'); b.innerHTML = `<img src="${PH}${p.src}-600.webp" alt="" loading="lazy" width="120" height="80"><span>${p.t}</span>`; b.onclick = () => openPhoto(p); p.b = b; strip.append(b); }
const cmp = $('#compare'), cimg = $('#compare img'), handle = $('#wipe');
function photoRect(p) { const [W, H] = CAMS[p.id].size; const top = 72, bot = vw < 760 ? 210 : 172, pad = vw < 760 ? 0 : 40; const k = Math.min((vw - pad * 2) / W, (vh - top - bot) / H); return { k, x: (vw - W * k) / 2, y: top + (vh - top - bot - H * k) / 2, w: W * k, h: H * k }; }
function photoPose(p) { const c = CAMS[p.id].c, r = photoRect(p); return { x: c[0], y: c[1], z: c[2], yaw: c[3], pitch: c[7], roll: c[8], f: c[4] * r.k / vh, ox: (r.x + c[5] * r.k - vw / 2) / vh, oy: (r.y + c[6] * r.k - vh / 2) / vh, near: p.near ?? .05, ex: p.ex ?? 1 }; }
function placeCompare() { const r = photoRect(photo); Object.assign(cmp.style, { left: r.x + 'px', top: r.y + 'px', width: r.w + 'px', height: r.h + 'px' }); }
function setWipe(v) { v = clamp(v, 0, 100); cmp.style.setProperty('--w', v + '%'); handle.value = v; }
const hideDoor = (k) => { for (const d of Object.values(DOORS)) for (const s of Object.values(d.sides)) s.visible = d.k !== k; }; // 문간에 서서 찍은 사진은 문짝을 치운다
async function openPhoto(p) {
  hideHint(); const id = ++walkId, need = p.show ?? [p.z ?? 'main'], from = mode === 'plan' ? null : zoneAt(st.x, st.y); if (!(await needRooms(need)) || id !== walkId) return;
  if (mode === 'plan') { mode = 'walk'; document.body.dataset.mode = 'walk'; press($('#m-walk'), true); press($('#m-plan'), false); planLook(false); }
  if (photo) press(photo.b, false); photo = p; press(p.b, true); p.b.scrollIntoView({ block: 'nearest', inline: 'center', behavior: reduce ? 'auto' : 'smooth' }); document.body.dataset.photo = '1'; cmp.classList.remove('on'); setEvening(!!p.eve); ring.visible = false;
  cimg.src = `${PH}${p.src}.webp`; cimg.alt = `실제 촬영 사진 — ${p.t}`; $('#cap').textContent = p.note ? `${p.t} · ${p.note}` : p.t; placeCompare(); setWipe(100);
  const hop = from !== null && (from !== (p.z ?? 'main') || p.show || shown); if (hop) { tw = null; await fade(true); if (photo !== p) return fade(false); }
  shown = need; flying = false; shutAll(); for (const k of p.open ?? []) { DOORS[k].open = true; DOORS[k].auto = false; DOORS[k].v = .999; } hideDoor(p.hide); updateVis(); if (hop) fade(false);
  go(photoPose(p), hop ? 1 : 1700, async () => { try { await cimg.decode(); } catch { /* 사진이 늦으면 바로 보여준다 */ } if (photo !== p) return; cmp.classList.add('on'); const t0 = performance.now(); (function s(t) { if (photo !== p || cmp.dataset.touched === p.id) return; const q = clamp((t - t0) / 1100, 0, 1); setWipe(100 - 50 * ease(q)); if (q < 1) requestAnimationFrame(s); })(t0); });
}
function closePhoto(silent) { if (!photo) return; const p0 = photo; walkId++; press(photo.b, false); photo = null; delete document.body.dataset.photo; delete cmp.dataset.touched; cmp.classList.remove('on'); shown = null; hideDoor(); const z = p0.z ?? 'main', s = canStand(st.x, st.y) && zoneAt(st.x, st.y) === z ? [st.x, st.y] : nearest(st.x, st.y, z); if (silent) Object.assign(st, { x: s[0], y: s[1], z: EYE, roll: 0, ox: 0, oy: 0, near: .05, ex: 1 }); updateVis(); if (!silent) { go({ x: s[0], y: s[1], z: EYE, roll: 0, f: freeF(), ox: 0, oy: 0, pitch: -.04, near: .05, ex: 1 }, 900); } }
handle.addEventListener('input', () => { cmp.dataset.touched = photo?.id; setWipe(+handle.value); });
$('#exit').onclick = () => closePhoto();

// ── 루프 ────────────────────────────────────────────────────
function resize() { vw = innerWidth; vh = innerHeight; renderer.setPixelRatio(Math.min(devicePixelRatio, small ? 1.75 : 2)); renderer.setSize(vw, vh, false); mirrors.forEach(sizeMirror); if (photo) { placeCompare(); Object.assign(st, photoPose(photo)); } else if (mode === 'plan') Object.assign(st, orbitPose()); else if (!tw) st.f = freeF(); dirty = 3; }
addEventListener('resize', resize);
let last = performance.now(), ready = false;
function frame(now) {
  requestAnimationFrame(frame); const el = Math.min(1500, now - last), dt = Math.min(50, el); last = now; if (!ready) return;
  if (tw?.r) { // 길 따라 걷기: 조금 앞을 바라보며 걷다가 마지막에 정해진 방향으로 돌아선다
    const { r, a, b } = tw, wait = tw.pass.find((p) => p.d.v < .55 && p.s - tw.s < .75); for (const p of tw.pass) if (p.s - (tw.s ?? 0) < 1.9 && !p.d.open) toggleDoor(p.d, true);
    tw.t = Math.min(1, tw.t + (wait && !reduce ? 0 : el / tw.dur)); const e = tw.t < .5 ? 2 * tw.t * tw.t : 1 - (-2 * tw.t + 2) ** 2 / 2; tw.s = e * r.len; [st.x, st.y] = along(r, tw.s); if (!Number.isFinite(st.x)) [st.x, st.y] = r.L[0];
    for (const k in b) st[k] = a[k] + (b[k] - a[k]) * Math.min(1, e * 1.6);
    if (tw.turn) { const q = along(r, tw.s + .9), rest = Math.hypot(q[0] - st.x, q[1] - st.y), end = tw.end !== undefined && (tw.t > .7 || rest < .5); if (end || rest > .12) { let d = (end ? tw.end : Math.atan2(q[1] - st.y, q[0] - st.x)) - st.yaw; d -= Math.round(d / (2 * Math.PI)) * 2 * Math.PI; const left = (1 - tw.t) * tw.dur; st.yaw += d * (end && left < 400 ? Math.min(1, el / Math.max(el, left)) : 1 - Math.exp(-el * .0034)); } }
    dirty = 3; if (tw.t >= 1) tw = null;
  } else if (tw) { tw.t = Math.min(1, tw.t + el / tw.dur); const e = ease(tw.t); for (const k in tw.a) st[k] = k === 'f' ? tw.a.f * (tw.b.f / tw.a.f) ** e : tw.a[k] + (tw.b[k] - tw.a[k]) * e; dirty = 3; if (tw.t >= 1) { const d = tw.done; tw = null; d?.(); } }
  else if (keys.size) { const v = dt * .0021; const fw = keys.has('f') - keys.has('b'), sd = keys.has('r') - keys.has('l'); if (fw || sd) step(fw * v, sd * v); const t = keys.has('tl') - keys.has('tr'); if (t) { st.yaw += t * dt * .0014; dirty = 3; } }
  if (light.v !== light.to) { light.v = light.to > light.v ? Math.min(light.to, light.v + el / (reduce ? 1 : 1100)) : Math.max(light.to, light.v - el / (reduce ? 1 : 1100)); setLight(ease(light.v)); dirty = 3; }
  for (const d of Object.values(DOORS)) {
    if (d.open && d.auto && !tw && !photo && d.v === 1) { const cx = (d.z[0] + d.z[1]) / 2, cy = (d.z[2] + d.z[3]) / 2; if (Math.hypot(st.x - cx, st.y - cy) > (SPACE[zoneAt(st.x, st.y)].fixed ? .42 : 1.7) && !inR(d.z, st.x, st.y)) toggleDoor(d, false); } // 지나온 문은 저절로 닫힌다
    const v = d.open ? 1 : 0; if (d.v !== v) { d.v = clamp(d.v + Math.sign(v - d.v) * el / (reduce ? 1 : 800), 0, 1); for (const s of Object.values(d.sides)) s.rotation.y = ease(d.v) * d.a; dirty = 3; }
  }
  if (dirty > 0) { dirty--; updateVis(); showZone(); applyCam(); renderer.toneMappingExposure = exposure(); renderer.render(scene, camera); }
}
manager.onError = (u) => { $('#loading').classList.add('fail'); $('#load-text').textContent = '파일을 불러오지 못했어요. 새로고침해 주세요.'; console.error('load fail', u); };
manager.onLoad = () => { if (ready || !DOORS.glass.sides.main) return; performance.mark('files'); rooms.main.state = 'ready'; resize(); captureEnv('main'); performance.mark('env'); updateVis(); setLight(0); applyCam(); renderer.compile(scene, camera); performance.mark('ready'); ready = true; dirty = 3; Object.assign(st, { f: freeF() }); go(room('living'), 2200); $('#loading').classList.add('done'); hintT = setTimeout(hideHint, 9000); setTimeout(loadAll, small ? 3500 : 1800); };
requestAnimationFrame(frame);
window.__room = { PHOTOS, setLight, exposure, DOORS, rooms, route, walkTo, visit, loadRoom, zoneAt, free, get shown() { return shown; }, get mode() { return mode; }, photoRect, photoPose, applyCam, camera, st, go, setMode, setEvening, openPhoto: (id) => openPhoto(PHOTOS.find((p) => p.id === id)), toggleDoor, canStand, scene, renderer, isIdle: () => !tw && Object.values(DOORS).every((d) => d.v === (d.open ? 1 : 0)) && light.v === light.to, info: () => renderer.info.render };

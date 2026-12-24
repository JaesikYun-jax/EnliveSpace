// node compress.mjs <node_modules 가 있는 폴더> in.glb out.glb ... — 좌표를 16비트로 줄이고 meshopt 로 압축한다
import { createRequire } from 'module';
import { pathToFileURL } from 'url';
import { statSync } from 'fs';
const [, , base, ...p] = process.argv; const R = createRequire(base + '/');
const imp = async (n) => import(pathToFileURL(R.resolve(n)));
const { NodeIO, PropertyType } = await imp('@gltf-transform/core'); const { EXTMeshoptCompression, KHRMeshQuantization } = await imp('@gltf-transform/extensions');
const { weld, dedup, prune, reorder, quantize } = await imp('@gltf-transform/functions'); const { MeshoptEncoder } = await imp('meshoptimizer');
await MeshoptEncoder.ready;
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization]).registerDependencies({ 'meshopt.encoder': MeshoptEncoder });
for (let i = 0; i < p.length; i += 2) {
  const d = await io.read(p[i]);
  await d.transform(dedup({ propertyTypes: [PropertyType.ACCESSOR, PropertyType.MESH] }), weld(), prune({ keepAttributes: true, keepLeaves: true }), reorder({ encoder: MeshoptEncoder }), quantize({ quantizePosition: 16, quantizeNormal: 10, quantizeTexcoord: 16, quantizationVolume: 'mesh' }));
  d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({ method: EXTMeshoptCompression.EncoderMethod.FILTER });
  await io.write(p[i + 1], d); console.log(p[i].split('/').pop(), (statSync(p[i]).size / 1024) | 0, '→', (statSync(p[i + 1]).size / 1024) | 0, 'KB', d.getRoot().listNodes().map((n) => n.getName()).join(' '));
}

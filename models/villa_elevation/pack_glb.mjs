// Shrinks the exported model for phones: node pack_glb.mjs in.glb out.glb   (needs @gltf-transform/core, /functions, /extensions)
import { NodeIO } from '@gltf-transform/core';
import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { dedup, prune, quantize, weld } from '@gltf-transform/functions';

const [input, output] = process.argv.slice(2);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS);
const doc = await io.read(input);
for (const mesh of doc.getRoot().listMeshes()) {
  for (const prim of mesh.listPrimitives()) {
    const mat = prim.getMaterial();
    if (!mat.getBaseColorTexture() && !mat.getNormalTexture()) prim.setAttribute('TEXCOORD_0', mat.getOcclusionTexture() ? prim.getAttribute('TEXCOORD_0') : null);
    if (!mat.getOcclusionTexture()) prim.setAttribute('TEXCOORD_1', null);
    const tint = prim.getAttribute('COLOR_0');
    if (tint && tint.getArray().every((v) => v > 0.999)) prim.setAttribute('COLOR_0', null);
  }
}
await doc.transform(dedup(), weld(), quantize({ quantizePosition: 16, quantizeNormal: 8, quantizeTexcoord: 16, quantizeColor: 8 }), prune({ keepAttributes: true }));
await io.write(output, doc);

// Run with the dependency versions in the CityCode homepage lockfile.
import fs from 'node:fs/promises';
import path from 'node:path';
import {execFileSync} from 'node:child_process';
import {createHash} from 'node:crypto';
import {NodeIO, Logger} from '@gltf-transform/core';
import {ALL_EXTENSIONS} from '@gltf-transform/extensions';
import {meshopt} from '@gltf-transform/functions';
import {MeshoptDecoder, MeshoptEncoder} from 'meshoptimizer';
import {read, write} from 'ktx-parse';

const [input, output] = process.argv.slice(2);
const scene = JSON.parse(await fs.readFile(path.join(input, 'scene.json')));
await Promise.all([MeshoptEncoder.ready, MeshoptDecoder.ready]);
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({
  'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder,
});
await fs.mkdir(path.join(output, 'districts'), {recursive:true});
const districts = [];
for (const item of scene.districts) {
  const doc = await io.read(path.join(input, 'districts', item.path));
  doc.setLogger(new Logger(Logger.Verbosity.ERROR));
  for (const tex of doc.getRoot().listTextures()) {
    const atlas = read(tex.getImage());
    if (atlas.globalData) throw Error('Expected a UASTC atlas');
    if (atlas.levels.length > 1 && item.bounds.max[2] < 110) {
      atlas.levels.shift();
      atlas.levelCount = atlas.levels.length;
      atlas.pixelWidth = Math.max(1, atlas.pixelWidth >> 1);
      atlas.pixelHeight = Math.max(1, atlas.pixelHeight >> 1);
      tex.setImage(write(atlas));
    }
  }
  for (const mesh of doc.getRoot().listMeshes()) for (const prim of mesh.listPrimitives()) {
    const position = prim.getAttribute('POSITION');
    const slots = prim.getAttribute('_BUILDING_SLOT').getArray();
    const groups = new Map();
    for (const index of prim.getIndices().getArray()) {
      const slot = slots[index];
      if (!groups.has(slot)) groups.set(slot, []);
      groups.get(slot).push(index);
    }
    if(groups.size !== item.instances.length) throw Error('Incomplete placements in '+item.id);
    const outputIndices = [];
    for (const indices of groups.values()) {
      const original = Array.from(new Set(indices));
      const toLocal = new Map(original.map((index,local)=>[index,local]));
      const xyz = new Float32Array(original.length*3);
      const attrs = new Float32Array(original.length*5);
      const normal = prim.getAttribute('NORMAL'), uv = prim.getAttribute('TEXCOORD_0');
      for (const [i,index] of original.entries()) {
        attrs.set(normal.getElement(index,[]),i*5);
        attrs.set(uv.getElement(index,[]),i*5+3);
      }
      const point = [];
      original.forEach((index,i)=>xyz.set(position.getElement(index,point),3*i));
      const local = Uint32Array.from(indices,index=>toLocal.get(index));
      const header = Uint32Array.of(original.length,local.length);
      const input = Buffer.concat([header,xyz,attrs,local].map(a=>Buffer.from(a.buffer)));
      const out = execFileSync(process.env.CITYCODE_SIMPLIFIER,[],{input,maxBuffer:64*1024*1024});
      for (let i=0;i<out.length;i+=4) outputIndices.push(original[out.readUInt32LE(i)]);
    }
    const used = Array.from(new Set(outputIndices));
    const map = new Map(used.map((index,i)=>[index,i]));
    for(const semantic of prim.listSemantics()) {
      const accessor=prim.getAttribute(semantic), source=accessor.getArray(), stride=accessor.getElementSize();
      const packed=new source.constructor(used.length*stride);
      used.forEach((index,i)=>packed.set(source.subarray(index*stride,(index+1)*stride),i*stride));
      accessor.setArray(packed);
    }
    prim.getIndices().setArray(Uint32Array.from(outputIndices,index=>map.get(index)));
  }
  await doc.transform(meshopt({encoder:MeshoptEncoder,level:'medium',quantizePosition:16}));
  const faces = doc.getRoot().listMeshes().flatMap(m => m.listPrimitives())
    .reduce((n, p) => n + p.getIndices().getCount()/3, 0);
  const bytes = await io.writeBinary(doc);
  await fs.writeFile(path.join(output,'districts',item.path),bytes);
  const {id, bounds, instances} = item;
  districts.push({id,bounds,instances,path:item.path,faces,bytes:bytes.length,
    sha256:createHash('sha256').update(bytes).digest('hex')});
}
await fs.writeFile(path.join(output,'districts.json'),JSON.stringify(districts));

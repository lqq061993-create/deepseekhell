import {MeshoptDecoder as D, MeshoptEncoder as E} from 'meshoptimizer';
import {zstdDecompressSync as dec,zstdCompressSync as enc} from 'node:zlib';
import {readFileSync as read,writeFileSync as write,readdirSync} from 'node:fs';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
await Promise.all([E.ready,D.ready]);
const dir=fileURLToPath(new URL('../Native/',import.meta.url));
for(const lod of ['','_LOD1','_LOD2','GinkgoGold','YulanBloom','RedPlumBloom']){
 const key='WhaleBayCity'+lod, input=process.argv[2]+'/'+key+'.';
 const h=read(input+'header'), n=h.readUInt32LE(86), chunks=[h];
 assert.equal(h.readUInt32LE(82),1);
 const indices=new Uint32Array(n);
 for(let j=0;j<n;j++)indices[j]=j;
 for(const [attr,offset,width] of [['index',78,4],['pos',22,12],['nor',26,4],['tan',30,4],['uv',38,4]]){
  const bytes=attr==='index'?Buffer.from(indices.buffer):read(input+attr);
  assert.equal(bytes.length,n*width);
  const packed=attr==='index'?E.encodeIndexBuffer(bytes,n,4):E.encodeVertexBufferLevel(bytes,n,width,2,0);
  const compressed=enc(packed);
  h.writeUInt32LE(compressed.length,offset);
  const test=Buffer.alloc(n*width);
  if(attr==='index') D.decodeIndexBuffer(test,n,width,dec(compressed));
  else D.decodeVertexBuffer(test,n,width,dec(compressed));
  assert.ok(bytes.equals(test),attr);
  chunks.push(compressed);
 }
 const path=readdirSync(dir).find(f=>new RegExp('^'+key+'_[a-f0-9]{32}\\.Geometry$').test(f));
 write(dir+path,Buffer.concat(chunks));
 console.log('Decoded and checked',path,n);
}

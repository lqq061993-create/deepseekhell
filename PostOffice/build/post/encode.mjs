import { createRequire } from 'node:module';
import { zstdDecompressSync as dec, zstdCompressSync as enc } from 'node:zlib';
import { readFileSync as read, writeFileSync as write } from 'node:fs';
import assert from 'node:assert/strict';

const req = createRequire(process.argv[3] + '/package.json');
const { MeshoptDecoder: D, MeshoptEncoder: E } = req('meshoptimizer');
await Promise.all([E.ready, D.ready]);

const info = JSON.parse(read(process.argv[2], 'utf8'));
for (const [key, meta] of Object.entries(info)) {
  const input = process.argv[4] + '/' + key + '.';
  const h = read(input + 'header');
  const nv = h.readUInt32LE(86);
  const ni = h.readUInt32LE(90);
  const chunks = [h];
  for (const [attr, offset, width, count] of [
    ['index', 78, 4, ni],
    ['pos',   22, 12, nv],
    ['nor',   26, 4, nv],
    ['tan',   30, 4, nv],
    ['uv',    38, 4, nv],
  ]) {
    const bytes = read(input + attr);
    assert.equal(bytes.length, count * width, key + ' ' + attr);
    const packed = attr === 'index'
      ? E.encodeIndexBuffer(bytes, ni, 4)
      : E.encodeVertexBufferLevel(bytes, nv, width, 2, 0);
    const compressed = enc(packed);
    h.writeUInt32LE(compressed.length, offset);
    const test = Buffer.alloc(count * width);
    if (attr === 'index') {
      D.decodeIndexBuffer(test, ni, width, dec(compressed));
      const orig = new Uint32Array(bytes.buffer, bytes.byteOffset, ni);
      const decI = new Uint32Array(test.buffer, test.byteOffset, ni);
      for (let t = 0; t < ni; t += 3) {
        const oa = orig[t], ob = orig[t+1], oc = orig[t+2];
        const da = decI[t], db = decI[t+1], dc = decI[t+2];
        assert.ok((da===oa && db===ob && dc===oc) || (da===ob && db===oc && dc===oa) || (da===oc && db===oa && dc===ob));
      }
    } else {
      D.decodeVertexBuffer(test, nv, width, dec(compressed));
      assert.ok(bytes.equals(test), key + ' roundtrip ' + attr);
    }
    chunks.push(compressed);
  }
  const finalBuf = Buffer.concat(chunks);
  write(meta.path, finalBuf);
  console.log(`  Encoded ${key.padEnd(30)}: ${(finalBuf.length/1024).toFixed(1).padStart(7)} KB | verts=${nv} idx=${ni}`);
}

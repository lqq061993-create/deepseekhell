// Regenerate source/BayPaths.cs from Network/walking_nodes.csv and Network/walking_links.csv.
// All link types are kept (walk, stairs, escalator, platform, skywalk, crossing); zero-length links are dropped.
const fs = require('node:fs');
function rows(p) {
  let s = fs.readFileSync(p, 'utf8');
  if (s.charCodeAt(0) == 0xFEFF) s = s.slice(1);
  const ls = s.split('\n'); const out = [];
  for (let i = 1; i < ls.length; i++) { const l = ls[i].trim(); if (l) out.push(l.split(',')); }
  return out;
}
const nr = rows('Network/walking_nodes.csv');
const lr = rows('Network/walking_links.csv');
// Merge duplicate coordinates (e.g. Bhall and B2X in the CSV): the later name points at the first node.
const idmap = {}; const ur = []; const unames = [];
for (const r of nr) {
  let found = -1;
  for (let k = 0; k < ur.length; k++) {
    const q = ur[k];
    const dx = +r[1] - +q[1], dy = +r[2] - +q[2], dz = +r[3] - +q[3];
    if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 0.001) { found = k; break; }
  }
  if (found < 0) { found = ur.length; ur.push(r); unames.push(r[0]); }
  else unames[found] += '+' + r[0];
  idmap[r[0]] = found;
}
function fnum(s) { return (s.indexOf('.') < 0 && s.indexOf('e') < 0 && s.indexOf('E') < 0) ? s + 'f' : s + 'f'; }
const N = [], L = [], T = [];
for (let i = 0; i < ur.length; i++) N.push('            new float3(' + fnum(ur[i][1]) + ',' + fnum(ur[i][2]) + ',' + fnum(ur[i][3]) + ')' + (i + 1 < ur.length ? ',' : '') + ' // ' + i + ' ' + unames[i]);
let skipped = 0;
for (const r of lr) {
  const a = idmap[r[0]], b = idmap[r[1]];
  if (a === undefined || b === undefined) throw new Error('unknown node in link ' + r.join(','));
  const pa = ur[a], pb = ur[b];
  const dx = +pa[1] - +pb[1], dy = +pa[2] - +pb[2], dz = +pa[3] - +pb[3];
  if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 0.001) { skipped++; continue; }
  L.push(a + ', ' + b); T.push('"' + r[2] + '"');
}
let out = '// Generated from Network/walking_nodes.csv and walking_links.csv by build/gen-baypaths.cjs.\n';
out += '// All link types (walk, stairs, escalator, platform, skywalk, crossing) become pedestrian sub-nets; zero-length links are skipped.\n';
out += 'using Unity.Mathematics;\n\nnamespace Dafeiyu.Pavilion\n{\n    internal static class BayPaths\n    {\n';
out += '        internal static readonly float3[] Nodes = new float3[]\n        {\n' + N.join(',\n') + '\n        };\n';
out += '        internal static readonly int[] Links = new int[]\n        {\n';
const lines = [];
for (let i = 0; i < L.length; i += 4) lines.push('            ' + L.slice(i, i + 4).join(', '));
out += lines.join(',\n') + '\n        };\n';
out += '        internal static readonly string[] LinkTypes = new string[]\n        {\n';
const tl = [];
for (let i = 0; i < T.length; i += 8) tl.push('            ' + T.slice(i, i + 8).join(', '));
out += tl.join(',\n') + '\n        };\n';
out += '    }\n}\n';
fs.writeFileSync('source/BayPaths.cs', out, 'utf8');
console.log('BayPaths.cs: nodes=' + ur.length + ' links=' + (L.length) + ' skippedZero=' + skipped);

// Offline network check for WhaleBayCity pedestrian graph:
// all 237 CSV links (walk/stairs/escalator/platform/skywalk/crossing) must be generated into source/BayPaths.cs,
// zero-length duplicate edges must be removed, and the whole graph must be reachable from South.
const fs = require('node:fs');
process.chdir(require('node:path').resolve(__dirname,'..'));
let failed = 0;
function ok(m) { console.log('OK   ' + m); }
function fail(m) { console.log('FAIL ' + m); failed++; }
function rows(p) {
  let s = fs.readFileSync(p, 'utf8');
  if (s.charCodeAt(0) == 0xFEFF) s = s.slice(1);
  const ls = s.split('\n'); const out = [];
  for (let i = 1; i < ls.length; i++) { const l = ls[i].trim(); if (l) out.push(l.split(',')); }
  return out;
}
const nr = rows('Network/walking_nodes.csv');
const lr = rows('Network/walking_links.csv');
const idmap = {}; const ur = [];
for (const r of nr) {
  let found = -1;
  for (let k = 0; k < ur.length; k++) {
    const q = ur[k];
    const dx = +r[1] - +q[1], dy = +r[2] - +q[2], dz = +r[3] - +q[3];
    if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 0.001) { found = k; break; }
  }
  if (found < 0) { found = ur.length; ur.push(r); }
  idmap[r[0]] = found;
}
const types = {};
for (const r of lr) types[r[2]] = (types[r[2]] || 0) + 1;
console.log('INFO CSV nodes=' + nr.length + ' (unique ' + ur.length + ') links=' + lr.length + ' types=' + JSON.stringify(types));
for (const t of ['walk', 'stairs', 'escalator', 'platform', 'skywalk', 'crossing'])
  if (!types[t]) fail('CSV missing link type ' + t);

const src = fs.readFileSync('source/BayPaths.cs', 'utf8');
const vals = src.split('new float3(').length - 1;
if (vals !== ur.length) fail('BayPaths.Nodes has ' + vals + ' nodes, CSV has ' + ur.length + ' unique positions');
else ok('BayPaths.Nodes has ' + ur.length + ' merged nodes');

const li = src.indexOf('Links');
const lt = src.indexOf('{', li);
const le = src.indexOf('}', lt);
const lnums = src.slice(lt + 1, le).split(',').map(x => x.trim()).filter(x => x.length).map(x => +x);
const edges = []; for (let i = 0; i + 1 < lnums.length; i += 2) edges.push([lnums[i], lnums[i + 1]]);
// Expected valid edges = CSV links minus zero-length ones (Bhall/B2X same position)
const pos = {}; ur.forEach((r, i) => { pos[i] = [+r[1], +r[2], +r[3]]; });
let expected = 0, zero = 0;
for (const r of lr) {
  const a = idmap[r[0]], b = idmap[r[1]];
  const dx = pos[a][0] - pos[b][0], dy = pos[a][1] - pos[b][1], dz = pos[a][2] - pos[b][2];
  if (Math.sqrt(dx * dx + dy * dy + dz * dz) < 0.001) zero++; else expected++;
}
console.log('INFO CSV valid edges=' + expected + ' zero=' + zero);
if (edges.length !== expected) fail('BayPaths.Links has ' + edges.length + ' edges, expected ' + expected + ' (all CSV types, zero-length removed)');
else ok('BayPaths.Links includes all valid CSV edges (' + edges.length + ')');

const tsi = src.indexOf('LinkTypes');
if (tsi < 0) fail('BayPaths has no LinkTypes array');
else {
  const tsb = src.indexOf('{', tsi); const tse = src.indexOf('}', tsb);
  const ltypes = src.slice(tsb + 1, tse).split(',').map(x => x.trim().replace(/^"|"$/g, '')).filter(x => x.length);
  if (ltypes.length !== edges.length) fail('LinkTypes length ' + ltypes.length + ' != Links ' + (edges.length));
  else {
    const got = {}; ltypes.forEach(t => { got[t] = (got[t] || 0) + 1; });
    console.log('INFO BayPaths types=' + JSON.stringify(got));
    for (const t of ['escalator', 'stairs', 'platform', 'skywalk'])
      if (!got[t]) fail('BayPaths missing ' + t + ' links');
    if (got.escalator !== 14) fail('escalator links ' + got.escalator + ' != 14');
    if (got.stairs !== 46) fail('stairs links ' + got.stairs + ' != 46');
    if (got.skywalk !== 51) fail('skywalk links ' + got.skywalk + ' != 51');
    if (!failed) ok('LinkTypes carries all CSV types (escalator 14, stairs 46, skywalk 51 ...)');
  }
}

// Graph reachability from South across BayPaths edges (node indices are 80+node in the prefab).
if (edges.length) {
  const adj = ur.map(() => []);
  for (const [a, b] of edges) { if (a < ur.length && b < ur.length) { adj[a].push(b); adj[b].push(a); } }
  const start = idmap['South']; const seen = ur.map(() => false); const st = [start]; seen[start] = true; let cnt = 0;
  while (st.length) { const u = st.pop(); cnt++; for (const v of adj[u]) if (!seen[v]) { seen[v] = true; st.push(v); } }
  if (cnt !== ur.length) {
    const miss = ur.map((r, i) => i).filter(i => !seen[i]).map(i => ur[i][0]);
    fail('BayPaths graph reaches only ' + cnt + '/' + ur.length + ' nodes from South; unreachable: ' + miss.slice(0, 20).join(','));
  } else ok('BayPaths graph reaches all ' + ur.length + ' merged nodes from South');
}

if (failed) throw new Error('station_walk_check: ' + failed + ' failure(s)');
console.log('RESULT PASSED');

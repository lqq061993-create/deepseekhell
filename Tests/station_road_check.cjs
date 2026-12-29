// Offline regression for station road placement: the import template must carry the final lot
// (TrainStation01 clone default lot is 25x14; on a 50x76 station the front road anchor is z=304m,
//  while the template lot would put it at z=56m -> the game reports no road access).
const fs = require('node:fs');
process.chdir(require('node:path').resolve(__dirname,'..'));
let failed = 0;
function ok(m) { console.log('OK   ' + m); }
function fail(m) { console.log('FAIL ' + m); failed++; }

const src = fs.readFileSync('source/Mod.cs', 'utf8');
const a = src.indexOf('private Task RunImporter');
const b = src.indexOf('private ObjectSubLaneInfo Line');
const body = src.slice(a, b > a ? b : a + 7000);
if (a < 0) fail('RunImporter not found in source/Mod.cs');
else {
  const ci = body.indexOf('Clone(');
  if (ci < 0) fail('RunImporter passes the builtin template unchanged; its lot (25x14 for TrainStation01) is used to build BuildingData at import time');
  else {
    const seg = body.slice(ci, ci + 600);
    if (!seg.includes('m_LotWidth') || !seg.includes('m_LotDepth')) fail('template clone exists but does not receive m_LotWidth/m_LotDepth from the target');
    else if (!/LotW|current\.Lot/.test(seg)) fail('template clone lot is not taken from the target');
    else ok('RunImporter gives the template clone the target lot before invoking ImportAssets');
  }
}

// Static target expectation
const m = /bay\.LotW\s*=\s*([0-9]+);\s*bay\.LotD\s*=\s*([0-9]+)/.exec(src);
if (!m || m[1] != '50' || m[2] != '76') fail('WhaleBayCity target lot is not 50x76 in CreateTargets');
else ok('target lot is 50x76 (front road anchor z = 304m)');

// Optional: validate the saved user prefab if present (set CS2_PROFILE to the game profile folder).
const prof = (process.env && process.env.CS2_PROFILE) ? process.env.CS2_PROFILE : null;
const dir = prof ? prof + '/ImportedData/WhaleBayCity' : null;
if (!dir) console.log('SKIP saved prefab check (set CS2_PROFILE)');
else try {
  const files = fs.readdirSync(dir).filter(f => f.endsWith('.Prefab') && f.indexOf('Mesh') < 0);
  if (files.length !== 1) { fail('saved prefab missing or duplicated'); }
  else {
    let s = fs.readFileSync(dir + '/' + files[0], 'utf8').replaceAll('$fstrref:', '');
    const j = JSON.parse(s);
    if (j.m_LotWidth !== 50 || j.m_LotDepth !== 76) fail('saved prefab lot is ' + j.m_LotWidth + 'x' + j.m_LotDepth + ', expected 50x76');
    else ok('saved prefab lot = 50x76');
    if (j.m_AccessType !== 0) fail('saved prefab access type is not Front(0)');
    else ok('saved prefab access type = Front');
    const meshes = j.m_Meshes.$rcontent;
    // The three courtyard trees are separate meshes. Resolve the station by CID.
    const mains = fs.readdirSync(dir).filter(f => /^WhaleBayCity Mesh_[a-f0-9]{32}\.Prefab$/.test(f));
    if (mains.length !== 1) throw new Error('missing or duplicate station mesh');
    const mf = mains[0];
    const cid = 'CID:' + fs.readFileSync(dir + '/' + mf + '.cid', 'utf8').trim();
    if (meshes.filter(m => m.m_Mesh === cid).length !== 1 || meshes[0].m_Mesh !== cid)
      fail('expected exactly one station mesh at index 0');
    else ok('saved prefab references the station mesh once at index 0');
    const ms = fs.readFileSync(dir + '/' + mf, 'utf8');
    const bounds=ms.slice(ms.indexOf('"m_Bounds"'));
    const values=[...bounds.matchAll(/"[xz]":\s*([-0-9.]+)/g)].map(m=>+m[1]);
    if(values.join(',') !== '-200,-304,200,304') fail('unexpected saved bounds '+values);
    ok('saved prefab main mesh is present; the game computes the front road anchor at m_LotDepth*4 = ' + (j.m_LotDepth * 4) + 'm');
  }
} catch (e) {
  fail('saved prefab check unavailable: ' + e.message);
}

if (failed) throw new Error('station_road_check: ' + failed + ' failure(s)');
console.log('RESULT PASSED');

"""Compile DroolingDragonStatue Art/Menu/tmp_native into complete native Cities: Skylines II assets."""
from pathlib import Path
from PIL import Image
import numpy as np
import hashlib, json, struct, subprocess, sys, re, copy, shutil

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "Native"
ART = ROOT / "Art" / "DroolingDragonStatue"
MENU = ROOT / "Menu"
SUB = NATIVE / "DroolingDragonStatue"
TMP = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tmp_native"
MESHOPT_DIR = Path(r"C:\Users\aaa20\.gemini\antigravity\brain\decf777e-5a61-46e1-a1a6-517110bdf385\scratch\meshopt_tools\node_modules")

NAME = "DroolingDragonStatue"
SUB.mkdir(parents=True, exist_ok=True)

def det_hash(tag: str) -> str:
    return hashlib.md5((f"DFY.{NAME}.{tag}").encode("utf8")).hexdigest()

def det_cid(tag: str) -> str:
    return hashlib.md5((f"DFY.CID.{NAME}.{tag}").encode("utf8")).hexdigest()

def swap_nibbles(hex32: str) -> bytes:
    return bytes.fromhex("".join(hex32[i:i+2][::-1] for i in range(0, 32, 2)))

def write_with_cid(path: Path, data: bytes, cid: str):
    path.write_bytes(data)
    path.with_name(path.name + ".cid").write_text(cid, encoding="ascii")

# ==============================================================================
# 1. Hardware-Spec Vectorized BC7 Mode 6 Encoder (128-bit blocks, 7-bit RGBA + P-bit + 4-bit indices)
# ==============================================================================
WEIGHTS4 = np.array([0, 4, 9, 13, 17, 21, 26, 30, 34, 38, 43, 47, 51, 55, 60, 64], dtype=np.int32)

def encode_bc7_mode6_mip(rgba: np.ndarray) -> bytes:
    """Encode HxWx4 uint8 RGBA image (already bottom-up) into BC7 Mode 6 blocks."""
    h, w, _ = rgba.shape
    # Pad tiny mip levels (<4x4) by edge replication
    ph = max(4, ((h + 3) // 4) * 4)
    pw = max(4, ((w + 3) // 4) * 4)
    if ph != h or pw != w:
        pad = np.empty((ph, pw, 4), dtype=np.uint8)
        pad[:h, :w] = rgba
        if pw > w:
            pad[:h, w:] = rgba[:, w-1:w]
        if ph > h:
            pad[h:, :] = pad[h-1:h, :]
        rgba = pad
        h, w = ph, pw

    # Reshape into (N_blocks, 16, 4) float32
    blocks = rgba.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(np.float32)
    n = blocks.shape[0]

    # Fast PCA-like principal axis via min/max bounding box + projection
    e0 = blocks.min(axis=1)  # (N, 4)
    e1 = blocks.max(axis=1)  # (N, 4)

    # Quantize endpoints to 7-bit + 1 shared P-bit (8-bit effective precision!)
    q0 = np.clip(np.rint(e0), 0, 255).astype(np.int32)
    q1 = np.clip(np.rint(e1), 0, 255).astype(np.int32)
    p0 = (q0.sum(axis=1) // 2) & 1  # shared LSB for endpoint 0
    p1 = (q1.sum(axis=1) // 2) & 1  # shared LSB for endpoint 1
    c0 = q0 >> 1  # 7-bit (N, 4)
    c1 = q1 >> 1  # 7-bit (N, 4)
    # Reconstructed 8-bit endpoints
    rec0 = ((c0 << 1) | p0[:, None]).astype(np.float32)
    rec1 = ((c1 << 1) | p1[:, None]).astype(np.float32)

    # Project each of 16 pixels onto segment [rec0, rec1] -> index 0..15
    d = rec1 - rec0  # (N, 4)
    denom = (d * d).sum(axis=1, keepdims=True)  # (N, 1)
    safe_denom = np.where(denom > 1e-5, denom, 1.0)
    t = ((blocks - rec0[:, None, :]) * d[:, None, :]).sum(axis=2) / safe_denom  # (N, 16)
    t = np.where(denom > 1e-5, np.clip(t, 0.0, 1.0), 0.0)
    idx = np.rint(t * 15.0).astype(np.int32)  # (N, 16) in [0..15]

    # Enforce BC7 Mode 6 anchor constraint: pixel 0 index MSB must be 0 (idx[:, 0] <= 7)!
    flip = idx[:, 0] >= 8
    if np.any(flip):
        c0_f, c1_f = c0[flip].copy(), c1[flip].copy()
        p0_f, p1_f = p0[flip].copy(), p1[flip].copy()
        c0[flip], c1[flip] = c1_f, c0_f
        p0[flip], p1[flip] = p1_f, p0_f
        idx[flip] = 15 - idx[flip]

    # Pack 128 bits per block into two uint64s (lo = bits 0..63, hi = bits 64..127)!
    lo = np.full(n, 0x40, dtype=np.uint64)  # bits 0..6 = mode 6 (0b1000000)
    lo |= (c0[:, 0].astype(np.uint64) & 0x7F) << np.uint64(7)
    lo |= (c1[:, 0].astype(np.uint64) & 0x7F) << np.uint64(14)
    lo |= (c0[:, 1].astype(np.uint64) & 0x7F) << np.uint64(21)
    lo |= (c1[:, 1].astype(np.uint64) & 0x7F) << np.uint64(28)
    lo |= (c0[:, 2].astype(np.uint64) & 0x7F) << np.uint64(35)
    lo |= (c1[:, 2].astype(np.uint64) & 0x7F) << np.uint64(42)
    lo |= (c0[:, 3].astype(np.uint64) & 0x7F) << np.uint64(49)
    lo |= (c1[:, 3].astype(np.uint64) & 0x7F) << np.uint64(56)
    lo |= (p0.astype(np.uint64) & 0x1) << np.uint64(63)

    hi = (p1.astype(np.uint64) & 0x1)  # bit 64 -> hi bit 0
    hi |= (idx[:, 0].astype(np.uint64) & 0x7) << np.uint64(1)  # bits 65..67 (3-bit anchor index!)
    for k in range(1, 16):
        hi |= (idx[:, k].astype(np.uint64) & 0xF) << np.uint64(4 + (k - 1) * 4)

    out = np.empty((n, 2), dtype="<u8")
    out[:, 0] = lo
    out[:, 1] = hi
    return out.tobytes()

def decode_bc7_mode6_block(blk16: bytes) -> np.ndarray:
    """Reference BC7 Mode 6 decoder for unit self-verification."""
    val = int.from_bytes(blk16, "little")
    assert (val & 0x7F) == 0x40, f"not mode 6: {val & 0x7F:#x}"
    def gb(off, n): return (val >> off) & ((1 << n) - 1)
    r0, r1 = gb(7, 7), gb(14, 7)
    g0, g1 = gb(21, 7), gb(28, 7)
    b0, b1 = gb(35, 7), gb(42, 7)
    a0, a1 = gb(49, 7), gb(56, 7)
    p0, p1 = gb(63, 1), gb(64, 1)
    e0 = np.array([(r0 << 1) | p0, (g0 << 1) | p0, (b0 << 1) | p0, (a0 << 1) | p0], dtype=np.int32)
    e1 = np.array([(r1 << 1) | p1, (g1 << 1) | p1, (b1 << 1) | p1, (a1 << 1) | p1], dtype=np.int32)
    idxs = [gb(65, 3)] + [gb(68 + (k - 1) * 4, 4) for k in range(1, 16)]
    px = np.zeros((16, 4), dtype=np.uint8)
    for k, ix in enumerate(idxs):
        w = WEIGHTS4[ix]
        px[k] = (((64 - w) * e0 + w * e1 + 32) >> 6).clip(0, 255)
    return px.reshape(4, 4, 4)

def encode_cs2_texture(png_path: Path, is_srgb: bool) -> bytes:
    im = Image.open(png_path).convert("RGBA")
    w, h = im.size
    assert w == h and (w & (w - 1)) == 0
    mips = int(round(np.log2(w))) + 1
    fmt = 108 if is_srgb else 109
    header = struct.pack("<HHHHBB", 5, w, h, 1, mips, fmt) + bytes.fromhex("02020110ffffffff")
    chunks = [header]
    cur = im
    for lvl in range(mips):
        arr = np.flipud(np.array(cur, dtype=np.uint8))  # Unity bottom-up orientation!
        blk = encode_bc7_mode6_mip(arr)
        if lvl == 0:
            # Round-trip decode first block and verify faithful reconstruction!
            dec0 = decode_bc7_mode6_block(blk[:16])
            err = float(np.abs(dec0.astype(np.float32) - arr[:4, :4].astype(np.float32)).mean())
            assert err < 6.0, f"BC7 round-trip error too high: {err}"
        chunks.append(blk)
        if cur.size[0] > 1:
            ns = max(1, cur.size[0] // 2)
            cur = cur.resize((ns, ns), Image.Resampling.LANCZOS)
    return b"".join(chunks)

if __name__ == "__main__":
  pass
# Clean any prior DroolingDragonStatue files in Native
for f in list(NATIVE.glob(f"{NAME}*")):
    if f.is_file():
        f.unlink()
for f in list(SUB.glob("*")):
    if f.is_file():
        f.unlink()

# ==============================================================================
# 2. Encode all 15 .Texture + 3 .Surface files!
# ==============================================================================
SLOTS = [
    ("BaseColor",   "_BaseColorMap",      True),
    ("ControlMask", "_ControlMask",       False),
    ("Emissive",    "_EmissiveColorMap",  True),
    ("MaskMap",     "_MaskMap",           False),
    ("Normal",      "_NormalMap",         False),
]
surf_template = next(NATIVE.glob("BlueWhalePavilionPark_[a-f0-9]*.Surface")).read_bytes()
assert len(surf_template) == 206

surf_cids = {}
for lod in ("", "_LOD1", "_LOD2"):
    key = NAME + lod
    tex_cids = {}
    for slot, shader_prop, is_srgb in SLOTS:
        png_p = ART / f"{key}_{slot}.png"
        tex_bytes = encode_cs2_texture(png_p, is_srgb)
        fh = det_hash(f"{key}_{slot}.Texture")
        cid = det_cid(f"{key}_{slot}.Texture")
        out_p = NATIVE / f"{key}_{slot}_{fh}.Texture"
        write_with_cid(out_p, tex_bytes, cid)
        tex_cids[shader_prop] = cid
        print(f"Texture {out_p.name}: {len(tex_bytes):,} bytes OK")

    # Patch exact 206-byte .Surface binary with our 5 nibble-swapped texture CIDs!
    sb = bytearray(surf_template)
    for shader_prop, cid in tex_cids.items():
        marker = shader_prop.encode("ascii") + b"\xff"
        pos = sb.find(marker)
        assert pos >= 0, f"missing {shader_prop} in Surface template"
        sb[pos + len(marker): pos + len(marker) + 16] = swap_nibbles(cid)
    sfh = det_hash(f"{key}.Surface")
    scid = det_cid(f"{key}.Surface")
    surf_p = NATIVE / f"{key}_{sfh}.Surface"
    write_with_cid(surf_p, bytes(sb), scid)
    surf_cids[key] = scid
    print(f"Surface {surf_p.name}: {len(sb)} bytes OK")

# ==============================================================================
# 3. Encode all 3 .Geometry files (exact meshoptimizer + zstd format!)
# ==============================================================================
geom_header_tpl = next(NATIVE.glob("WhaleBayCity_[a-f0-9]*.Geometry")).read_bytes()[:138]
assert struct.unpack_from("<HII", geom_header_tpl) == (1, 1, 3)

geom_info = {}
for lod in ("", "_LOD1", "_LOD2"):
    key = NAME + lod
    d = np.load(TMP / (key + ".npz"))
    p = d["pos"]
    assert np.isfinite(p).all() and p.shape[0] % 3 == 0
    v = p.reshape(-1, 3, 3)
    a, b, c = v.transpose(1, 0, 2)
    area = float(np.linalg.norm(np.cross(b - a, c - a), axis=1).sum() / 2.0)
    mn = p.min(0)
    mx = p.max(0)
    order = np.arange(len(p), dtype="<u4").reshape(-1, 3)[:, [0, 2, 1]].ravel()
    for k in d.files:
        d[k][order].tofile(TMP / (key + "." + k))
    hdr = bytearray(geom_header_tpl)
    struct.pack_into("<7I6f", hdr, 86, len(p), len(p), 1, 0, len(p), 0, len(p), *((mn + mx) / 2), *((mx - mn) / 2))
    (TMP / (key + ".header")).write_bytes(hdr)

    gfh = det_hash(f"{key}.Geometry")
    gcid = det_cid(f"{key}.Geometry")
    gpath = NATIVE / f"{key}_{gfh}.Geometry"
    gpath.with_name(gpath.name + ".cid").write_text(gcid, encoding="ascii")
    geom_info[key] = {
        "path": str(gpath),
        "cid": gcid,
        "count": int(len(p)),
        "area": area,
        "min": [float(x) for x in mn],
        "max": [float(x) for x in mx],
    }

# Run Node meshoptimizer + zstd encoder with round-trip verification!
node_code = f"""
import {{ MeshoptDecoder as D, MeshoptEncoder as E }} from '{(MESHOPT_DIR / "meshoptimizer/meshopt_encoder.mjs").as_uri()}';
"""
# Use dynamic import from MESHOPT_DIR cleanly via NODE_PATH / createRequire
encode_mjs = TMP / "encode_dragon_geom.mjs"
encode_mjs.write_text(
"""import { createRequire } from 'node:module';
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
  const n = h.readUInt32LE(86);
  assert.equal(h.readUInt32LE(82), 1);
  const chunks = [h];
  const indices = new Uint32Array(n);
  for (let j = 0; j < n; j++) indices[j] = j;
  for (const [attr, offset, width] of [['index', 78, 4], ['pos', 22, 12], ['nor', 26, 4], ['tan', 30, 4], ['uv', 38, 4]]) {
    const bytes = attr === 'index' ? Buffer.from(indices.buffer) : read(input + attr);
    assert.equal(bytes.length, n * width, key + ' ' + attr);
    const packed = attr === 'index' ? E.encodeIndexBuffer(bytes, n, 4) : E.encodeVertexBufferLevel(bytes, n, width, 2, 0);
    const compressed = enc(packed);
    h.writeUInt32LE(compressed.length, offset);
    const test = Buffer.alloc(n * width);
    if (attr === 'index') D.decodeIndexBuffer(test, n, width, dec(compressed));
    else D.decodeVertexBuffer(test, n, width, dec(compressed));
    assert.ok(bytes.equals(test), key + ' roundtrip ' + attr);
    chunks.push(compressed);
  }
  write(meta.path, Buffer.concat(chunks));
  console.log('Geometry encoded & verified:', key, 'verts=' + n, 'tris=' + (n / 3));
}
""",
    encoding="utf8",
)
meta_json = TMP / "dragon_geom_meta.json"
meta_json.write_text(json.dumps(geom_info, indent=2), encoding="utf8")
subprocess.run(["node", str(encode_mjs), str(meta_json), str(MESHOPT_DIR / "meshoptimizer"), str(TMP)], check=True)

# ==============================================================================
# 4. Generate 3 Mesh RenderPrefabs (LOD0 + LOD1 + LOD2) + Icon + 3 Locales + Main Building Prefab!
# ==============================================================================
mesh_cids = {}
for lod in ("_LOD2", "_LOD1", ""):
    key = NAME + lod
    tpl_name = f"BlueWhalePavilionPark{lod} Mesh_*.Prefab"
    tpl_p = next((NATIVE / "BlueWhalePavilionPark").glob(tpl_name))
    s = tpl_p.read_text(encoding="utf8")
    gm = geom_info[key]

    s = s.replace(f"BlueWhalePavilionPark{lod} Mesh", f"{key} Mesh")
    # Replace GeometryAsset CID & SurfaceAsset CID
    s = re.sub(r'("m_GeometryAsset": \$fstrref:"CID:)[a-f0-9]{32}"', lambda m: m.group(1) + gm["cid"] + '"', s)
    s = re.sub(r'("m_SurfaceAssets": \{[\s\S]*?CID:)[a-f0-9]{32}"', lambda m: m.group(1) + surf_cids[key] + '"', s)
    # Replace LOD mesh CIDs on LOD0
    if lod == "":
        s = re.sub(
            r'("m_LodMeshes": \{[\s\S]*?"\$rcontent": \[\s*\$fstrref:"CID:)[a-f0-9]{32}(",\s*\$fstrref:"CID:)[a-f0-9]{32}"',
            lambda m: m.group(1) + mesh_cids[NAME + "_LOD1"] + m.group(2) + mesh_cids[NAME + "_LOD2"] + '"',
            s,
        )
    # Update exact surface area, vertex/index count, bounds
    for prop, num in [("m_SurfaceArea", round(gm["area"], 2)), ("m_VertexCount", gm["count"]), ("m_IndexCount", gm["count"])]:
        s = re.sub(f'"{prop}": [0-9.eE+-]+', f'"{prop}": {num}', s)
    for pt, vals in [("min", gm["min"]), ("max", gm["max"])]:
        for axis, coord in zip("xyz", vals):
            s = re.sub(f'("{pt}": \\{{[^}}]*?"{axis}": )[-0-9.eE+]+', lambda m, c=coord: m.group(1) + str(round(c, 4)), s)

    mfh = det_hash(f"{key} Mesh.Prefab")
    mcid = det_cid(f"{key} Mesh.Prefab")
    mp = SUB / f"{key} Mesh_{mfh}.Prefab"
    write_with_cid(mp, s.encode("utf8"), mcid)
    mesh_cids[key] = mcid
    print(f"RenderPrefab {mp.name} OK")

# Icon asset
icon_bytes = (MENU / f"{NAME}_Icon.png").read_bytes()
icon_cid = det_cid(f"{NAME}_Icon_020.png")
write_with_cid(SUB / f"{NAME}_Icon_020.png", icon_bytes, icon_cid)

# Localization binary writer (exact C# BinaryWriter 7-bit string encoding matching CS2 LocaleAsset!)
def write_7bit_str(buf: bytearray, text: str):
    b = text.encode("utf8")
    n = len(b)
    while n >= 0x80:
        buf.append((n & 0x7F) | 0x80)
        n >>= 7
    buf.append(n)
    buf.extend(b)

def build_loc(sys_lang: str, locale_id: str, lang_name: str, title: str, desc: str) -> bytes:
    buf = bytearray(struct.pack("<H", 1))
    write_7bit_str(buf, sys_lang)
    write_7bit_str(buf, locale_id)
    write_7bit_str(buf, lang_name)
    buf.extend(struct.pack("<I", 2))
    write_7bit_str(buf, f"Assets.NAME[{NAME}]")
    write_7bit_str(buf, title)
    write_7bit_str(buf, f"Assets.DESCRIPTION[{NAME}]")
    write_7bit_str(buf, desc)
    buf.extend(struct.pack("<I", 0))
    return bytes(buf)

bldg_fh = det_hash(f"{NAME}.Prefab")
bldg_cid = det_cid(f"{NAME}.Prefab")

LOCALES = [
    ("zh-HANS", "ChineseSimplified",  "汉语",
     "口水龙雕像",
     "高达 46 米的圣诞口水龙巨型手办雕像矗立在 10×10 灰色地砖与花纹大理石广场中央。圆润呆萌死鱼眼与晶莹口水成为城市最吸睛的节庆地标，大幅提升周边吸引力、休闲度与游客到访量。每座城市限建一座。"),
    ("zh-HANT", "ChineseTraditional", "繁體中文",
     "口水龍雕像",
     "高達 46 公尺的聖誕口水龍巨型公仔雕像矗立於 10×10 灰色地磚與花紋大理石廣場中央。圓潤呆萌死魚眼與晶瑩口水成為城市最吸睛的節慶地標，大幅提升周邊吸引力、休閒度與遊客造訪量。每座城市限建一座。"),
    ("en-US",   "English",            "English",
     "Drooling Dragon Statue",
     "A towering 46 m Christmas chibi dragon figurine statue standing in a 10x10 gray stone-tiled plaza framed with patterned veined marble borders. Its round deadpan face and sparkling drool draw tourists citywide and boost leisure and attractiveness. One per city."),
]
for loc_id, sys_lang, lang_name, title, desc in LOCALES:
    loc_bytes = build_loc(sys_lang, loc_id, lang_name, title, desc)
    loc_cid = det_cid(f"{NAME}_{loc_id}.loc")
    lp = SUB / f"{NAME}_{bldg_fh}_{loc_id}.loc"
    write_with_cid(lp, loc_bytes, loc_cid)
    print(f"Locale {lp.name}: {len(loc_bytes)} bytes OK")

# Main BuildingPrefab JSON cloned from BlueWhalePavilionPark and upgraded to 10x10 DroolingDragonStatue!
bp_tpl = next(f for f in (NATIVE / "BlueWhalePavilionPark").glob("BlueWhalePavilionPark_*.Prefab") if " Mesh" not in f.name)
j = json.loads(bp_tpl.read_text(encoding="utf8").replace("$fstrref:", ""))
j["name"] = NAME
j["m_LotWidth"] = 10
j["m_LotDepth"] = 10
j["m_AccessType"] = 0
j["m_Meshes"]["$rcontent"][0]["m_Mesh"] = "CID:" + mesh_cids[NAME]

comps = {c["name"]: c for c in j["components"]["$rcontent"]}
comps["ServiceConsumption"].update(
    m_Upkeep=55000,
    m_ElectricityConsumption=1000,
    m_WaterConsumption=500,
    m_GarbageAccumulation=750,
    m_TelecomNeed=0,
)
comps["PlaceableObject"].update(m_ConstructionCost=1200000, m_XPReward=1500)
comps["ServiceCoverage"].update(m_Range=6500, m_Capacity=8000, m_Magnitude=22)
comps["Park"].update(m_MaintenancePool=4500, m_AllowHomeless=False)
comps["Attraction"].update(m_Attractiveness=120)
comps["LeisureProvider"].update(m_Efficiency=45, m_Resources=0, m_LeisureType=3)
comps["LeisureProfile"].update(m_LeisureTier=120, m_CustomLeisurePoints=35)
comps["VisitLocation"].update(m_Capacity=60)
comps["UIObject"].update(
    m_Priority=246,
    m_Icon="assetdb://global/" + icon_cid,
    m_IsDebugObject=False,
)

# Re-number Odin $id/$type/$rlength cleanly
def write_odin(path: Path, data: dict, cid: str):
    types, seen, ids = {}, {}, []
    def visit(x, scan):
        if isinstance(x, list):
            for t in x: visit(t, scan)
        elif isinstance(x, dict):
            if "$type" in x:
                v = x["$type"]
                n = int(str(v).split("|")[0])
                if scan:
                    if isinstance(v, str): types[n] = v.split("|")[1]
                else:
                    k = types[n]
                    if k in seen: x["$type"] = seen[k]
                    else:
                        seen[k] = len(seen)
                        x["$type"] = f"{seen[k]}|{k}"
                    if "$id" in x:
                        x["$id"] = len(ids)
                        ids.append(1)
                    if "$rlength" in x:
                        x["$rlength"] = len(x["$rcontent"])
            for t in x.values(): visit(t, scan)
    visit(data, True)
    visit(data, False)
    s = json.dumps(data, ensure_ascii=False, indent=4)
    s = re.sub(r'"((?:UnityGUID|CID):[0-9a-f]{32})"', r'$fstrref:"\1"', s)
    write_with_cid(path, (s + "\n").encode("utf8"), cid)

bp_path = SUB / f"{NAME}_{bldg_fh}.Prefab"
write_odin(bp_path, j, bldg_cid)
print(f"BuildingPrefab {bp_path.name} OK (total .cid in Native for {NAME}: {len(list(NATIVE.rglob(f'{NAME}*.cid')))})")

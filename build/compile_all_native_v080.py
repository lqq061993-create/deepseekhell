"""v0.8.0 Six-Building Native CS2 Compiler:
- 3 Lite buildings (original CIDs preserved for 100% save compatibility):
    WhaleBayCity (procedural clean Lite), BlueWhalePavilionPark, DroolingDragonStatue
- 3 HD buildings (new deterministic CIDs, sharing the 45 .Texture & 9 .Surface CIDs with their Lite siblings to save ~100MB VRAM!):
    WhaleBayCityHD, BlueWhalePavilionParkHD, DroolingDragonStatueHD
- All 18 .Geometry files use TRUE Indexed Vertex Sharing + meshoptimizer + zstd with exact cyclic-triangle roundtrip verification!
"""
from pathlib import Path
from PIL import Image
import numpy as np
import hashlib, json, struct, subprocess, sys, re, copy

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "Native"
ART = ROOT / "Art"
MENU = ROOT / "Menu"
TMP = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tmp_native"
MESHOPT_DIR = Path(r"C:\Users\aaa20\.gemini\antigravity\brain\decf777e-5a61-46e1-a1a6-517110bdf385\scratch\meshopt_tools\node_modules")

BASE_BUILDINGS = ("WhaleBayCity", "BlueWhalePavilionPark", "DroolingDragonStatue")
ALL_BUILDINGS = (
    ("WhaleBayCity",            "WhaleBayCity",            False),
    ("WhaleBayCityHD",          "WhaleBayCity",            True),
    ("BlueWhalePavilionPark",   "BlueWhalePavilionPark",   False),
    ("BlueWhalePavilionParkHD", "BlueWhalePavilionPark",   True),
    ("DroolingDragonStatue",    "DroolingDragonStatue",    False),
    ("DroolingDragonStatueHD",  "DroolingDragonStatue",    True),
)
SLOTS = [
    ("BaseColor",   True),
    ("ControlMask", False),
    ("Emissive",    True),
    ("MaskMap",     False),
    ("Normal",      False),
]

def det_hash(tag: str) -> str:
    return hashlib.md5((f"DFY.V080.{tag}").encode("utf8")).hexdigest()

def det_cid(tag: str) -> str:
    return hashlib.md5((f"DFY.V080.CID.{tag}").encode("utf8")).hexdigest()

def write_with_cid(path: Path, data: bytes, cid: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.with_name(path.name + ".cid").write_text(cid, encoding="ascii")

# ==============================================================================
# 1. Hardware-Spec Vectorized BC7 Mode 6 Texture Encoder
# ==============================================================================
def encode_bc7_mode6_mip(rgba: np.ndarray) -> bytes:
    h, w, _ = rgba.shape
    ph = max(4, ((h + 3) // 4) * 4)
    pw = max(4, ((w + 3) // 4) * 4)
    if ph != h or pw != w:
        pad = np.empty((ph, pw, 4), dtype=np.uint8)
        pad[:h, :w] = rgba
        if pw > w: pad[:h, w:] = rgba[:, w-1:w]
        if ph > h: pad[h:, :] = pad[h-1:h, :]
        rgba = pad; h, w = ph, pw
    blocks = rgba.reshape(h // 4, 4, w // 4, 4, 4).transpose(0, 2, 1, 3, 4).reshape(-1, 16, 4).astype(np.float32)
    n = blocks.shape[0]
    q0 = np.clip(np.rint(blocks.min(axis=1)), 0, 255).astype(np.int32)
    q1 = np.clip(np.rint(blocks.max(axis=1)), 0, 255).astype(np.int32)
    p0 = (q0.sum(axis=1) // 2) & 1
    p1 = (q1.sum(axis=1) // 2) & 1
    c0, c1 = q0 >> 1, q1 >> 1
    rec0 = ((c0 << 1) | p0[:, None]).astype(np.float32)
    rec1 = ((c1 << 1) | p1[:, None]).astype(np.float32)
    d = rec1 - rec0
    denom = (d * d).sum(axis=1, keepdims=True)
    safe_denom = np.where(denom > 1e-5, denom, 1.0)
    t = np.where(denom > 1e-5, np.clip(((blocks - rec0[:, None, :]) * d[:, None, :]).sum(axis=2) / safe_denom, 0.0, 1.0), 0.0)
    idx = np.rint(t * 15.0).astype(np.int32)
    flip = idx[:, 0] >= 8
    if np.any(flip):
        c0_f, c1_f = c0[flip].copy(), c1[flip].copy()
        p0_f, p1_f = p0[flip].copy(), p1[flip].copy()
        c0[flip], c1[flip] = c1_f, c0_f
        p0[flip], p1[flip] = p1_f, p0_f
        idx[flip] = 15 - idx[flip]
    lo = np.full(n, 0x40, dtype=np.uint64)
    lo |= (c0[:, 0].astype(np.uint64) & 0x7F) << np.uint64(7)
    lo |= (c1[:, 0].astype(np.uint64) & 0x7F) << np.uint64(14)
    lo |= (c0[:, 1].astype(np.uint64) & 0x7F) << np.uint64(21)
    lo |= (c1[:, 1].astype(np.uint64) & 0x7F) << np.uint64(28)
    lo |= (c0[:, 2].astype(np.uint64) & 0x7F) << np.uint64(35)
    lo |= (c1[:, 2].astype(np.uint64) & 0x7F) << np.uint64(42)
    lo |= (c0[:, 3].astype(np.uint64) & 0x7F) << np.uint64(49)
    lo |= (c1[:, 3].astype(np.uint64) & 0x7F) << np.uint64(56)
    lo |= (p0.astype(np.uint64) & 0x1) << np.uint64(63)
    hi = (p1.astype(np.uint64) & 0x1)
    hi |= (idx[:, 0].astype(np.uint64) & 0x7) << np.uint64(1)
    for k in range(1, 16):
        hi |= (idx[:, k].astype(np.uint64) & 0xF) << np.uint64(4 + (k - 1) * 4)
    out = np.empty((n, 2), dtype="<u8")
    out[:, 0], out[:, 1] = lo, hi
    return out.tobytes()

def encode_cs2_texture(png_path: Path, is_srgb: bool) -> bytes:
    im = Image.open(png_path).convert("RGBA")
    w, h = im.size
    assert w == h and (w & (w - 1)) == 0
    mips = int(round(np.log2(w))) + 1
    fmt = 108 if is_srgb else 109
    chunks = [struct.pack("<HHHHBB", 5, w, h, 1, mips, fmt) + bytes.fromhex("02020110ffffffff")]
    cur = im
    for _ in range(mips):
        chunks.append(encode_bc7_mode6_mip(np.flipud(np.array(cur, dtype=np.uint8))))
        if cur.size[0] > 1:
            ns = max(1, cur.size[0] // 2)
            cur = cur.resize((ns, ns), Image.Resampling.LANCZOS)
    return b"".join(chunks)

# Clean any prior *HD* files in Native before regenerating deterministically
for base in BASE_BUILDINGS:
    hd = base + "HD"
    for f in list(NATIVE.glob(f"{hd}*")):
        if f.is_file(): f.unlink()
    hd_dir = NATIVE / hd
    if hd_dir.exists():
        for f in list(hd_dir.glob("*")):
            if f.is_file(): f.unlink()
    hd_dir.mkdir(parents=True, exist_ok=True)

print("=== 1. Encoding 45 shared v5 BC7 Mode 6 .Texture files ===")
for b in BASE_BUILDINGS:
    for lod in ("", "_LOD1", "_LOD2"):
        key = b + lod
        for slot, is_srgb in SLOTS:
            png_p = ART / b / f"{key}_{slot}.png"
            matches = [p for p in NATIVE.glob(f"{key}_{slot}_*.Texture") if not p.name.endswith(".cid")]
            assert len(matches) == 1, f"Expected 1 .Texture for {key}_{slot}, got {matches}"
            matches[0].write_bytes(encode_cs2_texture(png_p, is_srgb))
        print(f"  {key:28s}: 5 BC7 textures updated OK")

# ==============================================================================
# 2. Weld vertices & compile ALL 18 TRUE-INDEXED .Geometry files (6 buildings x 3 LODs)
# ==============================================================================
print("\n=== 2. Welding vertices & compiling 18 TRUE-INDEXED .Geometry files ===")
geom_header_tpl = next(p for p in NATIVE.glob("WhaleBayCity_*.Geometry") if "_LOD" not in p.name).read_bytes()[:138]
assert struct.unpack_from("<HII", geom_header_tpl) == (1, 1, 3)

geom_info = {}
for name, base, is_hd in ALL_BUILDINGS:
    for lod in ("", "_LOD1", "_LOD2"):
        key = name + lod
        d = np.load(TMP / (key + ".npz"))
        p = d["pos"]
        assert np.isfinite(p).all() and p.shape[0] % 3 == 0
        order = np.arange(len(p), dtype="<u4").reshape(-1, 3)[:, [0, 2, 1]].ravel()
        pos_o = np.ascontiguousarray(p[order], dtype="<f4")
        nor_o = np.ascontiguousarray(d["nor"][order], dtype="<i2")
        tan_o = np.ascontiguousarray(d["tan"][order], dtype="<u2")
        uv_o  = np.ascontiguousarray(d["uv"][order],  dtype="<f2")

        v3 = pos_o.reshape(-1, 3, 3)
        va, vb, vc = v3.transpose(1, 0, 2)
        area = float(np.linalg.norm(np.cross(vb - va, vc - va), axis=1).sum() / 2.0)
        mn, mx = pos_o.min(0), pos_o.max(0)

        n_idx = len(pos_o)
        packed = np.empty((n_idx, 24), dtype=np.uint8)
        packed[:, 0:12]  = pos_o.view(np.uint8).reshape(n_idx, 12)
        packed[:, 12:16] = nor_o.view(np.uint8).reshape(n_idx, 4)
        packed[:, 16:20] = tan_o.view(np.uint8).reshape(n_idx, 4)
        packed[:, 20:24] = uv_o.view(np.uint8).reshape(n_idx, 4)
        row_view = packed.view(np.dtype((np.void, 24))).ravel()
        _, uniq_idx, inv = np.unique(row_view, return_index=True, return_inverse=True)
        order_u = np.argsort(uniq_idx)
        remap = np.empty_like(order_u)
        remap[order_u] = np.arange(len(order_u))
        uniq_idx = uniq_idx[order_u]
        indices = remap[inv].astype("<u4")
        n_vert = len(uniq_idx)

        np.ascontiguousarray(pos_o[uniq_idx]).tofile(TMP / (key + ".pos"))
        np.ascontiguousarray(nor_o[uniq_idx]).tofile(TMP / (key + ".nor"))
        np.ascontiguousarray(tan_o[uniq_idx]).tofile(TMP / (key + ".tan"))
        np.ascontiguousarray(uv_o[uniq_idx]).tofile(TMP / (key + ".uv"))
        indices.tofile(TMP / (key + ".index"))

        hdr = bytearray(geom_header_tpl)
        struct.pack_into("<7I6f", hdr, 86, n_vert, n_idx, 1, 0, n_idx, 0, n_vert, *((mn + mx) / 2), *((mx - mn) / 2))
        (TMP / (key + ".header")).write_bytes(hdr)

        if not is_hd:
            g_matches = [
                g for g in NATIVE.glob(f"{key}_*.Geometry")
                if not g.name.endswith(".cid") and (lod != "" or "_LOD" not in g.name) and not g.name.startswith(name + "HD")
            ]
            assert len(g_matches) == 1, f"Expected 1 .Geometry for {key}, got {g_matches}"
            gpath = g_matches[0]
            gcid = gpath.with_name(gpath.name + ".cid").read_text(encoding="ascii").strip()
        else:
            gfh = det_hash(f"{key}.Geometry")
            gcid = det_cid(f"{key}.Geometry")
            gpath = NATIVE / f"{key}_{gfh}.Geometry"
            gpath.with_name(gpath.name + ".cid").write_text(gcid, encoding="ascii")

        geom_info[key] = {
            "building": name, "base": base, "is_hd": is_hd, "lod": lod,
            "path": str(gpath), "cid": gcid,
            "verts": int(n_vert), "indices": int(n_idx), "tris": int(n_idx // 3),
            "area": area, "min": [float(x) for x in mn], "max": [float(x) for x in mx],
        }
        print(f"  {key:30s}: tris={n_idx//3:7,d} | indexed_verts={n_vert:7,d} ({(1-n_vert/n_idx)*100:4.1f}% shared)")

encode_mjs = TMP / "encode_all_18_geom.mjs"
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
""",
    encoding="utf8",
)
meta_json = TMP / "all_18_geom_meta.json"
meta_json.write_text(json.dumps(geom_info, indent=2), encoding="utf8")
subprocess.run(["node", str(encode_mjs), str(meta_json), str(MESHOPT_DIR / "meshoptimizer"), str(TMP)], check=True)

# ==============================================================================
# 3. Update 9 Lite Mesh Prefabs & Generate 9 HD Mesh Prefabs (sharing .Surface CIDs!)
# ==============================================================================
print("\n=== 3. Updating 9 Lite + Generating 9 HD Mesh RenderPrefabs ===")
mesh_cids = {}
for name, base, is_hd in ALL_BUILDINGS:
    for lod in ("_LOD2", "_LOD1", ""):
        key = name + lod
        base_key = base + lod
        gm = geom_info[key]
        src_matches = [p for p in (NATIVE / base).glob(f"{base_key} Mesh_*.Prefab") if not p.name.endswith(".cid")]
        assert len(src_matches) == 1, (base_key, src_matches)
        tpl_p = src_matches[0]
        s = tpl_p.read_text(encoding="utf8")

        if is_hd:
            s = s.replace(f"{base_key} Mesh", f"{key} Mesh")
            s = re.sub(r'("m_GeometryAsset": \$fstrref:"CID:)[a-f0-9]{32}"', lambda m: m.group(1) + gm["cid"] + '"', s)
            # Keep m_SurfaceAssets pointing directly at the shared Lite .Surface CID!
            if lod == "":
                s = re.sub(
                    r'("m_LodMeshes": \{[\s\S]*?"\$rcontent": \[\s*\$fstrref:"CID:)[a-f0-9]{32}(",\s*\$fstrref:"CID:)[a-f0-9]{32}"',
                    lambda m: m.group(1) + mesh_cids[name + "_LOD1"] + m.group(2) + mesh_cids[name + "_LOD2"] + '"',
                    s,
                )

        for prop, num in [("m_SurfaceArea", round(gm["area"], 2)), ("m_VertexCount", gm["verts"]), ("m_IndexCount", gm["indices"])]:
            s = re.sub(f'"{prop}": [0-9.eE+-]+', f'"{prop}": {num}', s)
        for pt, vals in [("min", gm["min"]), ("max", gm["max"])]:
            for axis, coord in zip("xyz", vals):
                s = re.sub(f'("{pt}": \\{{[^}}]*?"{axis}": )[-0-9.eE+]+', lambda m, c=coord: m.group(1) + str(round(c, 4)), s)

        if not is_hd:
            tpl_p.write_text(s, encoding="utf8", newline="\n")
            mcid = tpl_p.with_name(tpl_p.name + ".cid").read_text(encoding="ascii").strip()
            mesh_cids[key] = mcid
        else:
            mfh = det_hash(f"{key} Mesh.Prefab")
            mcid = det_cid(f"{key} Mesh.Prefab")
            mp = NATIVE / name / f"{key} Mesh_{mfh}.Prefab"
            write_with_cid(mp, s.encode("utf8"), mcid)
            mesh_cids[key] = mcid
        print(f"  MeshPrefab {key:30s}: verts={gm['verts']:,d}, idx={gm['indices']:,d}")

# ==============================================================================
# 4. Write 6 Localized .loc Sets, 6 Menu Icons & 3 New HD BuildingPrefabs!
# ==============================================================================
print("\n=== 4. Writing Icons, Localizations & HD BuildingPrefabs ===")

def write_7bit_str(buf: bytearray, text: str):
    b = text.encode("utf8")
    n = len(b)
    while n >= 0x80:
        buf.append((n & 0x7F) | 0x80); n >>= 7
    buf.append(n); buf.extend(b)

def build_loc(asset_name: str, sys_lang: str, locale_id: str, lang_name: str, title: str, desc: str) -> bytes:
    buf = bytearray(struct.pack("<H", 1))
    write_7bit_str(buf, sys_lang); write_7bit_str(buf, locale_id); write_7bit_str(buf, lang_name)
    buf.extend(struct.pack("<I", 2))
    write_7bit_str(buf, f"Assets.NAME[{asset_name}]"); write_7bit_str(buf, title)
    write_7bit_str(buf, f"Assets.DESCRIPTION[{asset_name}]"); write_7bit_str(buf, desc)
    buf.extend(struct.pack("<I", 0))
    return bytes(buf)

LOC_TEXT = {
    "WhaleBayCity": {
        "zh-HANS": ("蓝色大肥鱼站 · 新春宫城（流畅版）", "50×76 大型综合交通枢纽（独立程序化低模精修版，零糊边高帧率）。配备 32 米花岗岩玉石牌坊、金书「符」字地铁标志、深灰花岗岩与暖砂岩现实风广场、18 条错层铁路/地铁/有轨电车、L2 高架高速、L1 公交环网与西侧停车场。"),
        "zh-HANT": ("藍色大肥魚站 · 新春宮城（流暢版）", "50×76 大型綜合交通樞紐（獨立程式化低模精修版，零糊邊高幀率）。配備 32 公尺花崗岩玉石牌坊、金書「符」字捷運標誌、深灰花崗岩與暖砂岩現實風廣場、18 條錯層軌交、L2 高架高速、L1 公車環網與西側停車場。"),
        "en-US":   ("Blue Whale Bay Station · Spring Palace (Lite)", "50x76 grand multimodal hub (procedurally optimized Lite edition for high FPS). Features a 32m granite-and-jade entrance paifang, golden calligraphic 'Fu' metro emblems, flamed granite & warm sandstone plaza, 18 staggered rail/metro/tram tracks, L2 highway, L1 busways & west parking."),
    },
    "WhaleBayCityHD": {
        "zh-HANS": ("蓝色大肥鱼站 · 新春宫城（高模版）", "50×76 大型综合交通枢纽（完整高模典藏版，已去白地毯、去高光白光并启用顶点共享索引）。配备 32 米花岗岩玉石牌坊、金书「符」字地铁标志、深灰花岗岩与暖砂岩现实风广场及完整 18 条错层轨交、高速、公交与停车系统。"),
        "zh-HANT": ("藍色大肥魚站 · 新春宮城（高模版）", "50×76 大型綜合交通樞紐（完整高模典藏版，已去白地毯、去高光白光並啟用頂點共享索引）。配備 32 公尺花崗岩玉石牌坊、金書「符」字捷運標誌、深灰花崗岩與暖砂岩現實風廣場及完整 18 條錯層軌交、高速、公車與停車系統。"),
        "en-US":   ("Blue Whale Bay Station · Spring Palace (HD)", "50x76 grand multimodal hub (full-detail HD collector edition, glare-free matte PBR with indexed vertices). Features the 32m granite-and-jade paifang, golden 'Fu' metro emblems, granite & sandstone plaza, and full 18-track rail/metro/tram, highway, bus & parking network."),
    },
    "BlueWhalePavilionPark": {
        "zh-HANS": ("大肥鱼 · 蓝鲸幻想馆（流畅版）", "8×8 滨海主题地标公园（精修流畅版）。深青灰板岩地面、温润木栈道与哑光暖灰露台搭配双鲸尾喷泉池与蓝鲸吉祥物，显著提升周边吸引力与市民休闲度。"),
        "zh-HANT": ("大肥魚 · 藍鯨幻想館（流暢版）", "8×8 濱海主題地標公園（精修流暢版）。深青灰板岩地面、溫潤木棧道與霧面暖灰露台搭配雙鯨尾噴泉池與藍鯨吉祥物，顯著提升周邊吸引力與市民休閒度。"),
        "en-US":   ("Dafeiyu · Blue Whale Pavilion (Lite)", "8x8 coastal landmark park (optimized Lite edition). Features deep coastal slate paving, warm boardwalk walkways, matte terrazzo roof deck, twin whale-tail pools, and the Blue Whale mascot."),
    },
    "BlueWhalePavilionParkHD": {
        "zh-HANS": ("大肥鱼 · 蓝鲸幻想馆（高模版）", "8×8 滨海主题地标公园（完整高模典藏版，已去白地毯、去高光白光并启用顶点共享索引）。完整保留 5 万面精细造型与滨海板岩/暖木栈道现实风材质。"),
        "zh-HANT": ("大肥魚 · 藍鯨幻想館（高模版）", "8×8 濱海主題地標公園（完整高模典藏版，已去白地毯、去高光白光並啟用頂點共享索引）。完整保留 5 萬面精細造型與濱海板岩/暖木棧道現實風材質。"),
        "en-US":   ("Dafeiyu · Blue Whale Pavilion (HD)", "8x8 coastal landmark park (full-detail 50k-tri HD edition, glare-free PBR with indexed vertices). Features deep coastal slate paving, warm boardwalk walkways, matte terrazzo roof deck, and twin whale-tail pools."),
    },
    "DroolingDragonStatue": {
        "zh-HANS": ("口水龙雕像（流畅版）", "10×10 巨型圣诞口水龙雕像广场（精修流畅版）。高 46 米圆润大头口水龙手办矗立于深暖灰花岗岩圆台，四周铺设中深灰花岗岩地砖与纹理大理石花纹边界，哑光无反光，大幅提升吸引力与游客到访量。"),
        "zh-HANT": ("口水龍雕像（流暢版）", "10×10 巨型聖誕口水龍雕像廣場（精修流暢版）。高 46 公尺圓潤大頭口水龍公仔矗立於深暖灰花崗岩圓台，四周鋪設中深灰花崗岩地磚與紋理大理石花紋邊界，霧面無反光，大幅提升吸引力與遊客造訪量。"),
        "en-US":   ("Drooling Dragon Statue (Lite)", "10x10 monumental 46m Christmas chibi dragon statue (optimized Lite edition). Stands on a dark warm-gray granite plinth framed by civic granite pavers and veined marble borders, completely matte and glare-free."),
    },
    "DroolingDragonStatueHD": {
        "zh-HANS": ("口水龙雕像（高模版）", "10×10 巨型圣诞口水龙雕像广场（14.5 万面超高细节高模典藏版，已去白雪盘、去高光白光并启用顶点共享索引）。圆润大头手办雕像搭配深暖灰花岗岩圆台、灰色花岗岩地砖与花纹大理石边界。"),
        "zh-HANT": ("口水龍雕像（高模版）", "10×10 巨型聖誕口水龍雕像廣場（14.5 萬面超高細節高模典藏版，已去白雪盤、去高光白光並啟用頂點共享索引）。圓潤大頭公仔雕像搭配深暖灰花崗岩圓台、灰色花崗岩地磚與花紋大理石邊界。"),
        "en-US":   ("Drooling Dragon Statue (HD)", "10x10 monumental 46m Christmas chibi dragon statue (145k-tri HD collector edition, glare-free matte PBR with indexed vertices). Stands on a dark warm-gray granite plinth framed by civic granite pavers and veined marble borders."),
    },
}
LANG_META = [
    ("zh-HANS", "ChineseSimplified",  "汉语"),
    ("zh-HANT", "ChineseTraditional", "繁體中文"),
    ("en-US",   "English",            "English"),
]

def write_odin(path: Path, data: dict, cid: str = None):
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
    visit(data, True); visit(data, False)
    s = json.dumps(data, ensure_ascii=False, indent=4)
    s = re.sub(r'"((?:UnityGUID|CID):[0-9a-f]{32})"', r'$fstrref:"\1"', s)
    raw = (s + "\n").encode("utf8")
    if cid is not None:
        write_with_cid(path, raw, cid)
    else:
        path.write_bytes(raw)

# Clean UI priority layout so each HD sits right next to its Lite sibling without collisions:
# WhaleBayCity: keep existing priority, WhaleBayCityHD: +1
# BlueWhalePavilionPark: 245, BlueWhalePavilionParkHD: 246, DroolingDragonStatue: 247, DroolingDragonStatueHD: 248
PARK_PRIORITIES = {
    "BlueWhalePavilionPark": 245,
    "BlueWhalePavilionParkHD": 246,
    "DroolingDragonStatue": 247,
    "DroolingDragonStatueHD": 248,
}

for name, base, is_hd in ALL_BUILDINGS:
    # 1) Icon
    icon_bytes = (MENU / f"{name}_Icon.png").read_bytes()
    icon_p = NATIVE / name / f"{name}_Icon_020.png"
    if not is_hd:
        icon_p.write_bytes(icon_bytes)
        icon_cid = icon_p.with_name(icon_p.name + ".cid").read_text(encoding="ascii").strip()
    else:
        icon_cid = det_cid(f"{name}_Icon_020.png")
        write_with_cid(icon_p, icon_bytes, icon_cid)

    # 2) BuildingPrefab
    lite_bp = next(f for f in (NATIVE / base).glob(f"{base}_*.Prefab") if " Mesh" not in f.name)
    j = json.loads(lite_bp.read_text(encoding="utf8").replace("$fstrref:", ""))
    comps = {c["name"]: c for c in j["components"]["$rcontent"]}

    if not is_hd:
        if name in PARK_PRIORITIES:
            comps["UIObject"]["m_Priority"] = PARK_PRIORITIES[name]
            write_odin(lite_bp, j)
        bp_stem = lite_bp.stem  # e.g. WhaleBayCity_<hash>
        for loc_id, sys_lang, lang_name in LANG_META:
            title, desc = LOC_TEXT[name][loc_id]
            lp = NATIVE / name / f"{bp_stem}_{loc_id}.loc"
            lp.write_bytes(build_loc(name, sys_lang, loc_id, lang_name, title, desc))
    else:
        j["name"] = name
        j["m_Meshes"]["$rcontent"][0]["m_Mesh"] = "CID:" + mesh_cids[name]
        comps["UIObject"]["m_Icon"] = "assetdb://global/" + icon_cid
        if name in PARK_PRIORITIES:
            comps["UIObject"]["m_Priority"] = PARK_PRIORITIES[name]
        else:
            comps["UIObject"]["m_Priority"] = int(comps["UIObject"].get("m_Priority", 0)) + 1
        bfh = det_hash(f"{name}.Prefab")
        bcid = det_cid(f"{name}.Prefab")
        bp_out = NATIVE / name / f"{name}_{bfh}.Prefab"
        write_odin(bp_out, j, bcid)
        for loc_id, sys_lang, lang_name in LANG_META:
            title, desc = LOC_TEXT[name][loc_id]
            lp = NATIVE / name / f"{name}_{bfh}_{loc_id}.loc"
            write_with_cid(lp, build_loc(name, sys_lang, loc_id, lang_name, title, desc), det_cid(f"{name}_{loc_id}.loc"))
    print(f"  Building {name:26s} OK (Priority={comps['UIObject']['m_Priority']})")

all_cids = list(NATIVE.rglob("*.cid"))
print(f"\nALL_6_NATIVE_BUILDINGS_COMPILED_OK! Total .cid assets in Native/: {len(all_cids)}")

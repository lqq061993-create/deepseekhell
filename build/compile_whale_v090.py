"""v0.9.0 Focused Native CS2 Compiler — updates ONLY WhaleBayCity & WhaleBayCityHD!
Leaves BlueWhalePavilionPark, BlueWhalePavilionParkHD, DroolingDragonStatue, DroolingDragonStatueHD 100% byte-identical!
- Encodes 15 shared v5 BC7 Mode 6 .Texture files for WhaleBayCity (3 LODs x 5 slots)
- Welds & compiles 6 TRUE-INDEXED .Geometry files (WhaleBayCity & WhaleBayCityHD x 3 LODs) with meshoptimizer + zstd cyclic roundtrip check
- Updates 6 Mesh.Prefab files (preserving all existing CIDs!)
- Generates Menu/WhaleBayCityHD_Icon.png with crisp gold 'HD' corner badge + updates 2 Native icons & 6 .loc files!
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import json, struct, subprocess, sys, re

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ROOT / "Native"
ART = ROOT / "Art"
MENU = ROOT / "Menu"
TMP = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "tmp_native"
MESHOPT_DIR = Path(r"C:\Users\aaa20\.gemini\antigravity\brain\decf777e-5a61-46e1-a1a6-517110bdf385\scratch\meshopt_tools\node_modules")

TARGETS = (
    ("WhaleBayCity",   False),
    ("WhaleBayCityHD", True),
)
SLOTS = [
    ("BaseColor",   True),
    ("ControlMask", False),
    ("Emissive",    True),
    ("MaskMap",     False),
    ("Normal",      False),
]

# ==============================================================================
# 0. Stamp gold 'HD' badge on Menu/WhaleBayCityHD_Icon.png from fresh WhaleBayCity_Icon.png
# ==============================================================================
def make_hd_icon(src_png: Path, dst_png: Path):
    im = Image.open(src_png).convert("RGBA")
    draw = ImageDraw.Draw(im)
    w, h = im.size
    bw, bh = 132, 64
    x0, y0 = w - bw - 18, 18
    x1, y1 = x0 + bw, y0 + bh
    draw.rounded_rectangle([x0, y0, x1, y1], radius=14, fill=(28, 32, 42, 232), outline=(228, 184, 78, 255), width=4)
    try:
        font = ImageFont.truetype(r"C:\Windows\Fonts\segoeuib.ttf", 40)
    except Exception:
        font = ImageFont.load_default()
    bbox = draw.textbbox((0, 0), "HD", font=font)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = x0 + (bw - tw) // 2 - bbox[0]
    ty = y0 + (bh - th) // 2 - bbox[1]
    draw.text((tx, ty), "HD", font=font, fill=(246, 214, 118, 255))
    im.save(dst_png)
    print(f"  Stamped gold HD badge -> {dst_png.name}")

make_hd_icon(MENU / "WhaleBayCity_Icon.png", MENU / "WhaleBayCityHD_Icon.png")

# ==============================================================================
# 1. Hardware-Spec Vectorized BC7 Mode 6 Texture Encoder (15 WhaleBayCity shared textures)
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

print("=== 1. Encoding 15 shared WhaleBayCity v5 BC7 .Texture files ===")
for lod in ("", "_LOD1", "_LOD2"):
    key = "WhaleBayCity" + lod
    for slot, is_srgb in SLOTS:
        png_p = ART / "WhaleBayCity" / f"{key}_{slot}.png"
        matches = [p for p in NATIVE.glob(f"{key}_{slot}_*.Texture") if not p.name.endswith(".cid")]
        assert len(matches) == 1, f"Expected 1 .Texture for {key}_{slot}, got {matches}"
        matches[0].write_bytes(encode_cs2_texture(png_p, is_srgb))
    print(f"  {key:24s}: 5 BC7 textures updated OK")

# ==============================================================================
# 2. Weld vertices & compile ONLY the 6 WhaleBayCity / WhaleBayCityHD TRUE-INDEXED .Geometry files
# ==============================================================================
print("\n=== 2. Welding & compiling 6 TRUE-INDEXED .Geometry files (WhaleBayCity & HD) ===")
geom_header_tpl = next(p for p in NATIVE.glob("WhaleBayCity_*.Geometry") if "_LOD" not in p.name and not p.name.endswith(".cid")).read_bytes()[:138]
assert struct.unpack_from("<HII", geom_header_tpl) == (1, 1, 3)

geom_info = {}
for name, is_hd in TARGETS:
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

        g_matches = [
            g for g in NATIVE.glob(f"{key}_*.Geometry")
            if not g.name.endswith(".cid")
            and (lod != "" or "_LOD" not in g.name)
            and (is_hd or not g.name.startswith("WhaleBayCityHD"))
        ]
        assert len(g_matches) == 1, f"Expected 1 existing .Geometry for {key}, got {g_matches}"
        gpath = g_matches[0]
        geom_info[key] = {
            "path": str(gpath),
            "verts": int(n_vert), "indices": int(n_idx), "tris": int(n_idx // 3),
            "area": area, "min": [float(x) for x in mn], "max": [float(x) for x in mx],
        }
        print(f"  {key:24s}: tris={n_idx//3:7,d} | indexed_verts={n_vert:7,d} ({(1-n_vert/n_idx)*100:4.1f}% shared)")

encode_mjs = TMP / "encode_whale_6_geom.mjs"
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
  console.log(`  Encoded ${key.padEnd(24)}: ${(finalBuf.length/1024).toFixed(1).padStart(7)} KB | verts=${nv} idx=${ni}`);
}
""",
    encoding="utf8",
)
meta_json = TMP / "whale_6_geom_meta.json"
meta_json.write_text(json.dumps(geom_info, indent=2), encoding="utf8")
subprocess.run(["node", str(encode_mjs), str(meta_json), str(MESHOPT_DIR / "meshoptimizer"), str(TMP)], check=True)

# ==============================================================================
# 3. Update 6 Mesh.Prefab files in place (preserving ALL CIDs!)
# ==============================================================================
print("\n=== 3. Updating 6 WhaleBayCity / WhaleBayCityHD Mesh.Prefabs ===")
for name, _ in TARGETS:
    for lod in ("_LOD2", "_LOD1", ""):
        key = name + lod
        gm = geom_info[key]
        matches = [p for p in (NATIVE / name).glob(f"{key} Mesh_*.Prefab") if not p.name.endswith(".cid")]
        assert len(matches) == 1, (key, matches)
        p = matches[0]
        s = p.read_text(encoding="utf8")
        for prop, num in [("m_SurfaceArea", round(gm["area"], 2)), ("m_VertexCount", gm["verts"]), ("m_IndexCount", gm["indices"])]:
            s = re.sub(f'"{prop}": [0-9.eE+-]+', f'"{prop}": {num}', s)
        for pt, vals in [("min", gm["min"]), ("max", gm["max"])]:
            for axis, coord in zip("xyz", vals):
                s = re.sub(f'("{pt}": \\{{[^}}]*?"{axis}": )[-0-9.eE+]+', lambda m, c=coord: m.group(1) + str(round(c, 4)), s)
        p.write_text(s, encoding="utf8", newline="\n")
        print(f"  Updated {p.name:48s}: verts={gm['verts']:,d}, idx={gm['indices']:,d}")

# ==============================================================================
# 4. Update 2 Icons & 6 .loc files for WhaleBayCity & WhaleBayCityHD
# ==============================================================================
print("\n=== 4. Updating Icons & Localizations for WhaleBayCity & WhaleBayCityHD ===")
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
        "zh-HANS": ("蓝色大肥鱼站 · 新春宫城（流畅版）", "50×76 华夏地域古建综合交通枢纽（流畅版）。配备左青龙右金凤巨型立体浮雕立柱、多花样实景铺装地砖、京派/徽派马头墙/晋派/岭南镬耳墙/闽南燕尾脊/巴蜀六系古建、32 米花岗岩玉石牌坊、金书「福」字地铁宝塔、独立电车站台雨棚及铁/电/公三系地标标志、四式灯笼风铃与空中孔明灯。"),
        "zh-HANT": ("藍色大肥魚站 · 新春宮城（流暢版）", "50×76 華夏地域古建綜合交通樞紐（流暢版）。配備左青龍右金鳳巨型立體浮雕立柱、多花樣實景鋪裝地磚、京派/徽派馬頭牆/晉派/嶺南鑊耳牆/閩南燕尾脊/巴蜀六系古建、32 公尺花崗岩玉石牌坊、金書「福」字捷運寶塔、獨立電車月台雨棚及鐵/電/公三系地標標誌、四式燈籠風鈴與空中孔明燈。"),
        "en-US":   ("Blue Whale Bay Station · Spring Palace (Lite)", "50x76 regional Chinese ancient-architecture multimodal hub (Lite). Features colossal asymmetric Dragon/Phoenix high-relief columns, multi-pattern tiled paving, Imperial/Huizhou/Jin/Lingnan/Minnan/Bashu buildings, 32m granite-jade paifang, golden 'Fu' metro pagoda, dedicated tram canopy, 3-mode transit landmarks, 4 lantern styles, wind chimes & floating sky lanterns."),
    },
    "WhaleBayCityHD": {
        "zh-HANS": ("蓝色大肥鱼站 · 新春宫城（高模版）", "50×76 华夏地域古建综合交通枢纽（完整高模典藏版，哑光零高光+顶点共享索引）。配备左青龙右金凤巨型立体浮雕立柱、多花样实景铺装地砖、京派/徽派马头墙/晋派/岭南镬耳墙/闽南燕尾脊/巴蜀六系古建、32 米花岗岩玉石牌坊、金书「福」字地铁宝塔、独立电车站台雨棚及三系地标、四式灯笼风铃与 64 盏空中孔明灯。"),
        "zh-HANT": ("藍色大肥魚站 · 新春宮城（高模版）", "50×76 華夏地域古建綜合交通樞紐（完整高模典藏版，霧面零高光+頂點共享索引）。配備左青龍右金鳳巨型立體浮雕立柱、多花樣實景鋪裝地磚、京派/徽派馬頭牆/晉派/嶺南鑊耳牆/閩南燕尾脊/巴蜀六系古建、32 公尺花崗岩玉石牌坊、金書「福」字捷運寶塔、獨立電車月台雨棚及三系地標、四式燈籠風鈴與 64 盞空中孔明燈。"),
        "en-US":   ("Blue Whale Bay Station · Spring Palace (HD)", "50x76 regional Chinese ancient-architecture multimodal hub (full-detail HD edition, glare-free matte PBR + indexed vertices). Features colossal asymmetric Dragon/Phoenix high-relief columns, multi-pattern tiled paving, 6 regional Chinese styles, 32m granite-jade paifang, golden 'Fu' metro pagoda, dedicated tram canopy, 3-mode landmarks, 4 lantern styles, wind chimes & 64 sky lanterns."),
    },
}
LANG_META = [
    ("zh-HANS", "ChineseSimplified",  "汉语"),
    ("zh-HANT", "ChineseTraditional", "繁體中文"),
    ("en-US",   "English",            "English"),
]

for name, _ in TARGETS:
    (NATIVE / name / f"{name}_Icon_020.png").write_bytes((MENU / f"{name}_Icon.png").read_bytes())
    bp = next(f for f in (NATIVE / name).glob(f"{name}_*.Prefab") if " Mesh" not in f.name and not f.name.endswith(".cid"))
    for loc_id, sys_lang, lang_name in LANG_META:
        title, desc = LOC_TEXT[name][loc_id]
        lp = NATIVE / name / f"{bp.stem}_{loc_id}.loc"
        assert lp.exists(), f"Missing existing .loc: {lp}"
        lp.write_bytes(build_loc(name, sys_lang, loc_id, lang_name, title, desc))
    print(f"  Updated Icon + 3 .loc files for {name}")

print("\nWHALEBAYCITY_V090_NATIVE_COMPILE_OK!")

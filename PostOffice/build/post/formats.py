"""BC7, .loc and Odin serialization shared with the repository v0.8.0 compiler."""
from pathlib import Path
import struct, re, json
from PIL import Image
import numpy as np

def write_with_cid(path: Path, data: bytes, cid: str):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    path.with_name(path.name + ".cid").write_text(cid, encoding="ascii")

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

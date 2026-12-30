"""v0.9.0 WhaleBayCity Texture & UV Atlas Overhaul (runs on pristine origin/main textures):
- Resizes mascot 'girl' region from 1632x1632 -> 1408x1408 (zero visible loss!) to unlock 680,000 px of crisp
  dedicated architectural texture strips inside the 2048x2048 atlas!
- Generates 4 crisp multi-pattern architectural PAVING TILE textures (+ matching Normal Map carved mortar seams!):
    1. tile_granite   (Main plaza: flamed gray granite staggered ashlar slabs)
    2. tile_promenade (Grand avenue: warm sandstone & charcoal diamond/key-fret ceremonial pavers)
    3. tile_garden    (East garden & metro plaza: Suzhou blue-gray ice-crackle / begonia stone paving)
    4. tile_transit   (West bus & parking: dark charcoal basalt herringbone/striped plaza pavers)
- Generates 8 Regional Chinese Architecture Wall/Roof textures (+ Normal Maps!):
    5. wall_huizhou   (Huizhou/Suzhou warm-ivory weathered lime plaster)
    6. wall_qingzhuan (Shanxi/Guanzhong carved blue-gray brick masonry)
    7. tile_daiwa     (Dark blue-gray tubular slate roof tiles)
    8. tile_jade_roof (Lingnan emerald-peacock glazed tubular roof tiles)
    9. tile_minnan    (Minnan warm terracotta-orange curved roof tiles)
   10. wall_minnan    (Minnan red-brick & ashlar stone '出砖入石' masonry)
   11. wood_bashu     (Bashu/Xiangxi dark cedar timber lattice)
   12. relief_granite (Speckled carved granite high-relief stone)
- Fixes metro emblem to bold imperial golden calligraphic '福' (福气的福!) in STXINWEI.TTF (BaseColor + Emissive)
- Zeroes MaskMap G=0 (Coat) and B=0, applies HDR-safe albedo shoulder, and updates SourceModel/Assets/uv.json!
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import numpy as np
import json, math

ROOT = Path(__file__).resolve().parents[1]
ART = ROOT / "Art" / "WhaleBayCity"
UV_PATH = ROOT / "SourceModel" / "Assets" / "uv.json"
rng = np.random.default_rng(2026090)

W = H = 2048

def px_to_uv(x0, y0, x1, y1, inset=4):
    """Convert PIL top-left pixel box to Blender/CS2 bottom-left UV box with safe mipmap bleed inset."""
    return [
        round((x0 + inset) / W, 8),
        round(1.0 - (y1 - inset) / H, 8),
        round((x1 - inset) / W, 8),
        round(1.0 - (y0 + inset) / H, 8),
    ]

def height_to_normal(hmap: np.ndarray, strength: float = 2.6) -> np.ndarray:
    """Convert float32 heightmap [0..1] into tangent-space RGB normal map (uint8, +Y up)."""
    gx = (np.roll(hmap, -1, axis=1) - np.roll(hmap, 1, axis=1)) * 0.5 * strength
    gy = (np.roll(hmap, -1, axis=0) - np.roll(hmap, 1, axis=0)) * 0.5 * strength
    nx = -gx
    ny = gy  # PIL Y goes down, normal +G goes up
    nz = np.ones_like(hmap)
    ln = np.sqrt(nx*nx + ny*ny + nz*nz)
    out = np.empty((*hmap.shape, 4), dtype=np.uint8)
    out[..., 0] = np.clip(np.rint((nx / ln * 0.5 + 0.5) * 255), 0, 255)
    out[..., 1] = np.clip(np.rint((ny / ln * 0.5 + 0.5) * 255), 0, 255)
    out[..., 2] = np.clip(np.rint((nz / ln * 0.5 + 0.5) * 255), 0, 255)
    out[..., 3] = 255
    return out

def soft_hdr_shoulder(rgb_u8: np.ndarray, knee: float = 204.0, ceiling: float = 216.0) -> np.ndarray:
    f = rgb_u8.astype(np.float32)
    over = np.maximum(0.0, f - knee)
    return np.clip(np.rint(np.minimum(f, knee) + over * ((ceiling - knee) / (255.0 - knee))), 0, 255).astype(np.uint8)

def paint_swatch_grain(arr, x0, y0, x1, y1, rgb, grain=5.5):
    h, w = max(1, y1 - y0), max(1, x1 - x0)
    patch = np.array(rgb, dtype=np.float32)[None, None, :] + rng.normal(0.0, grain, size=(h, w, 1))
    arr[y0:y1, x0:x1, :3] = np.clip(np.rint(patch), 0, 255).astype(np.uint8)
    arr[y0:y1, x0:x1, 3] = 255

# ==============================================================================
# Procedural High-Res Architectural Texture Generators (216x216 px each!)
# ==============================================================================
def gen_tile_granite(sz=216):
    """1. Staggered flamed gray granite ashlar paving slabs with bold dark mortar joints."""
    im = Image.new("RGBA", (sz, sz), (62, 66, 72, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    rows, cols = 6, 4
    rh, cw = sz / rows, sz / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0 = int(round(c * cw + off)) + 2
            y0 = int(round(r * rh)) + 2
            x1 = int(round((c + 1) * cw + off)) - 2
            y1 = int(round((r + 1) * rh)) - 2
            if x1 <= 0 or x0 >= sz: continue
            tone = int(rng.integers(-13, 14))
            col = (104 + tone, 108 + tone, 115 + tone, 255)
            dr.rectangle([max(0, x0), max(0, y0), min(sz - 1, x1), min(sz - 1, y1)], fill=col)
            # Subtle inner highlight bevel
            dr.rectangle([max(0, x0+1), max(0, y0+1), min(sz - 1, x1-1), min(sz - 1, y1-1)],
                         outline=(118 + tone, 122 + tone, 129 + tone, 255), width=1)
            hmap[max(0, y0):min(sz, y1+1), max(0, x0):min(sz, x1+1)] = 0.85
    arr = np.array(im, dtype=np.float32)
    speck = rng.normal(0.0, 6.5, size=(sz, sz, 1))
    arr[..., :3] = np.clip(arr[..., :3] + speck, 0, 255)
    hmap = np.clip(hmap + rng.normal(0.0, 0.04, size=(sz, sz)), 0, 1)
    return arr.astype(np.uint8), height_to_normal(hmap, 3.2), 34

def gen_tile_promenade(sz=216):
    """2. Warm honed sandstone & charcoal diamond-inlaid ceremonial promenade pavers."""
    im = Image.new("RGBA", (sz, sz), (74, 68, 60, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    n = 4
    step = sz // n
    for r in range(n):
        for c in range(n):
            x0, y0 = c * step + 2, r * step + 2
            x1, y1 = (c + 1) * step - 2, (r + 1) * step - 2
            tone = int(rng.integers(-9, 10))
            is_alt = (r + c) % 2 == 0
            base = (158 + tone, 146 + tone, 128 + tone, 255) if is_alt else (142 + tone, 131 + tone, 115 + tone, 255)
            dr.rectangle([x0, y0, x1, y1], fill=base, outline=(96, 89, 78, 255), width=1)
            hmap[y0:y1+1, x0:x1+1] = 0.85
            # Classic dark-granite inlaid corner diamonds at every tile intersection!
            cx, cy = (x0 + x1) // 2, (y0 + y1) // 2
            if is_alt:
                d = 10
                dr.polygon([(cx, cy-d), (cx+d, cy), (cx, cy+d), (cx-d, cy)], fill=(78, 82, 88, 255), outline=(176, 152, 98, 255))
                hmap[cy-d:cy+d, cx-d:cx+d] = 0.92
    # Crisp perimeter dark-granite & warm-gold inlay border stripes
    for k in range(n + 1):
        p = min(sz - 1, k * step)
        for q in range(n + 1):
            qq = min(sz - 1, q * step)
            dr.polygon([(p, max(0, qq-6)), (min(sz-1, p+6), qq), (p, min(sz-1, qq+6)), (max(0, p-6), qq)], fill=(68, 72, 78, 255))
    arr = np.array(im, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0.0, 5.0, size=(sz, sz, 1)), 0, 255)
    return arr.astype(np.uint8), height_to_normal(hmap, 3.0), 40

def gen_tile_garden(sz=216):
    """3. Suzhou Jiangnan blue-gray octagonal + begonia/ice-crackle courtyard stone paving."""
    im = Image.new("RGBA", (sz, sz), (56, 62, 68, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    n = 4
    step = sz // n
    for r in range(n):
        for c in range(n):
            cx, cy = c * step + step // 2, r * step + step // 2
            rad = step // 2 - 2
            o = int(rad * 0.44)
            poly = [
                (cx - o, cy - rad), (cx + o, cy - rad),
                (cx + rad, cy - o), (cx + rad, cy + o),
                (cx + o, cy + rad), (cx - o, cy + rad),
                (cx - rad, cy + o), (cx - rad, cy - o),
            ]
            tone = int(rng.integers(-11, 12))
            dr.polygon(poly, fill=(102 + tone, 112 + tone, 118 + tone, 255), outline=(66, 74, 80, 255))
            # Inner carved begonia petal inset
            ri = rad // 2
            dr.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], outline=(84, 96, 102, 255), width=2)
            # Small warm-stone diamond at corners between octagons
            dr.polygon([(c*step, r*step-7), (c*step+7, r*step), (c*step, r*step+7), (c*step-7, r*step)], fill=(138, 134, 122, 255))
    arr = np.array(im, dtype=np.float32)
    # Build heightmap from luminance contrast (dark grout = recessed!)
    lum = arr[..., :3].mean(axis=2) / 255.0
    hmap = np.clip((lum - 0.22) * 2.5, 0.0, 1.0)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0.0, 5.5, size=(sz, sz, 1)), 0, 255)
    return arr.astype(np.uint8), height_to_normal(hmap, 3.0), 36

def gen_tile_transit(sz=216):
    """4. Heavy-duty dark charcoal basalt herringbone/striped transit plaza pavers."""
    im = Image.new("RGBA", (sz, sz), (46, 50, 56, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    bw, bh = 27, 13
    for r in range(sz // bh + 1):
        for c in range(sz // bw + 2):
            off = (bw // 2) if (r % 2 == 1) else 0
            x0, y0 = c * bw - off + 1, r * bh + 1
            x1, y1 = x0 + bw - 2, y0 + bh - 2
            if x1 <= 0 or x0 >= sz or y1 <= 0 or y0 >= sz: continue
            tone = int(rng.integers(-10, 11))
            # Subtle dark-slate & cool-basalt alternating bands
            shade = 82 + tone + (8 if (r // 4) % 2 == 0 else -4)
            dr.rectangle([max(0, x0), max(0, y0), min(sz-1, x1), min(sz-1, y1)], fill=(shade, shade + 4, shade + 10, 255))
            hmap[max(0, y0):min(sz, y1+1), max(0, x0):min(sz, x1+1)] = 0.82
    arr = np.array(im, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0.0, 5.0, size=(sz, sz, 1)), 0, 255)
    return arr.astype(np.uint8), height_to_normal(hmap, 2.8), 34

def gen_wall_huizhou(sz=216):
    """5. Huizhou / Suzhou warm-ivory lime plaster wall ('粉墙') with natural rain-wash patina (non-glaring!)."""
    y = np.linspace(0.0, 1.0, sz)[:, None]
    x = np.linspace(0.0, 1.0, sz)[None, :]
    # Subtle top-eave damp shadow & gentle warm plaster wash
    wash = 0.90 + 0.08 * np.sin(y * math.pi) - 0.07 * np.exp(-((y - 0.06) / 0.09) ** 2)
    streak = 0.03 * np.sin(x * 19.0 + np.sin(y * 7.0)) * (1.0 - y * 0.5)
    base = np.zeros((sz, sz, 4), dtype=np.float32)
    base[..., 0] = 198.0 * (wash + streak)
    base[..., 1] = 193.0 * (wash + streak)
    base[..., 2] = 183.0 * (wash + streak)
    base[..., :3] += rng.normal(0.0, 3.2, size=(sz, sz, 1))
    base[..., 3] = 255.0
    hmap = 0.5 + rng.normal(0.0, 0.03, size=(sz, sz)).astype(np.float32)
    return np.clip(base, 0, 255).astype(np.uint8), height_to_normal(hmap, 0.8), 28

def gen_wall_qingzhuan(sz=216):
    """6. Shanxi / Guanzhong carved blue-gray brick masonry ('青砖墙')."""
    im = Image.new("RGBA", (sz, sz), (126, 128, 124, 255))  # light lime mortar
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    rows, cols = 12, 6
    rh, cw = sz / rows, sz / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw + off) - 1, int((r + 1) * rh) - 1
            if x1 <= 0 or x0 >= sz: continue
            t = int(rng.integers(-12, 13))
            dr.rectangle([max(0, x0), max(0, y0), min(sz-1, x1), min(sz-1, y1)], fill=(86 + t, 92 + t, 98 + t, 255))
            hmap[max(0, y0):min(sz, y1+1), max(0, x0):min(sz, x1+1)] = 0.88
    arr = np.array(im, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0.0, 4.5, size=(sz, sz, 1)), 0, 255)
    return arr.astype(np.uint8), height_to_normal(hmap, 2.8), 32

def gen_tubular_roof(sz=216, ridge_rgb=(66, 74, 84), valley_rgb=(40, 46, 54), gloss=52):
    """7/8/9. Fluted Chinese tubular clay/glazed roof tiles (黛瓦 / 翡翠绿琉璃瓦 / 闽南红陶瓦)."""
    x = np.linspace(0, 1, sz)[None, :]
    y = np.linspace(0, 1, sz)[:, None]
    # 12 vertical fluted ribs + 10 horizontal overlapping tile courses
    rib = 0.5 + 0.5 * np.cos(x * 12.0 * 2.0 * math.pi)
    course = (y * 10.0) % 1.0
    lap_shadow = np.where(course < 0.14, 0.72 + 2.0 * course, 1.0)
    mix = (rib[..., None] * np.array(ridge_rgb, dtype=np.float32) + (1.0 - rib[..., None]) * np.array(valley_rgb, dtype=np.float32)) * lap_shadow[..., None]
    out = np.empty((sz, sz, 4), dtype=np.uint8)
    out[..., :3] = np.clip(np.rint(mix + rng.normal(0.0, 3.0, size=(sz, sz, 1))), 0, 255)
    out[..., 3] = 255
    hmap = (rib * 0.7 + (1.0 - course) * 0.3).astype(np.float32)
    return out, height_to_normal(hmap, 3.4), gloss

def gen_wall_minnan(sz=216):
    """10. Minnan '出砖入石' crimson-brick & warm-granite alternating masonry."""
    im = Image.new("RGBA", (sz, sz), (138, 132, 122, 255))
    dr = ImageDraw.Draw(im)
    hmap = np.zeros((sz, sz), dtype=np.float32)
    rows, cols = 10, 5
    rh, cw = sz / rows, sz / cols
    for r in range(rows):
        off = (cw * 0.5) if (r % 2 == 1) else 0.0
        for c in range(-1, cols + 1):
            x0, y0 = int(c * cw + off) + 1, int(r * rh) + 1
            x1, y1 = int((c + 1) * cw + off) - 1, int((r + 1) * rh) - 1
            if x1 <= 0 or x0 >= sz: continue
            t = int(rng.integers(-10, 11))
            if (r + c) % 3 == 0:
                col = (146 + t, 140 + t, 130 + t, 255)  # warm ashlar granite block
            else:
                col = (152 + t, 64 + t//2, 46 + t//2, 255)  # Minnan yan-zhi red brick
            dr.rectangle([max(0, x0), max(0, y0), min(sz-1, x1), min(sz-1, y1)], fill=col)
            hmap[max(0, y0):min(sz, y1+1), max(0, x0):min(sz, x1+1)] = 0.85
    arr = np.array(im, dtype=np.float32)
    arr[..., :3] = np.clip(arr[..., :3] + rng.normal(0.0, 4.5, size=(sz, sz, 1)), 0, 255)
    return arr.astype(np.uint8), height_to_normal(hmap, 2.8), 34

def gen_wood_bashu(sz=216):
    """11. Southwest Bashu dark cedar timber framing & vertical wood-grain planks."""
    x = np.linspace(0, 1, sz)[None, :]
    y = np.linspace(0, 1, sz)[:, None]
    plank = (x * 8.0) % 1.0
    seam = np.where((plank < 0.06) | (plank > 0.94), 0.65, 1.0)
    grain = 0.92 + 0.08 * np.sin(x * 85.0 + 3.0 * np.sin(y * 12.0))
    out = np.empty((sz, sz, 4), dtype=np.uint8)
    out[..., 0] = np.clip(np.rint(92 * grain * seam), 0, 255)
    out[..., 1] = np.clip(np.rint(58 * grain * seam), 0, 255)
    out[..., 2] = np.clip(np.rint(40 * grain * seam), 0, 255)
    out[..., 3] = 255
    hmap = (seam * 0.8 + grain * 0.2).astype(np.float32)
    return out, height_to_normal(hmap, 2.2), 44

def gen_relief_granite(sz=216):
    """12. Carved flamed speckled granite stone for colossal relief columns."""
    base = np.full((sz, sz, 4), 255, dtype=np.float32)
    speck = rng.normal(0.0, 11.0, size=(sz, sz, 1))
    coarse = rng.normal(0.0, 5.0, size=(sz // 4, sz // 4, 1)).repeat(4, 0).repeat(4, 1)
    base[..., 0] = 114.0 + speck[..., 0] + coarse[..., 0]
    base[..., 1] = 118.0 + speck[..., 0] + coarse[..., 0]
    base[..., 2] = 124.0 + speck[..., 0] + coarse[..., 0]
    # Subtle horizontal carved stone course lines
    for y0 in range(36, sz, 36):
        base[y0:y0+2, :, :3] *= 0.72
    hmap = np.clip(0.6 + (speck[..., 0] / 40.0), 0.0, 1.0).astype(np.float32)
    for y0 in range(36, sz, 36):
        hmap[y0:y0+2, :] = 0.15
    return np.clip(base, 0, 255).astype(np.uint8), height_to_normal(hmap, 2.4), 38

def draw_metro_fu_blessing(bc: np.ndarray, em: np.ndarray, uv_box):
    """Paint bold imperial golden calligraphic '福' (福气的福!) inside uv.json['metro']!"""
    u0, v0, u1, v1 = uv_box
    px0, px1 = max(0, int(round(u0 * W)) - 4), min(W, int(round(u1 * W)) + 4)
    py0, py1 = max(0, int(round((1.0 - v1) * H)) - 4), min(H, int(round((1.0 - v0) * H)) + 4)
    tw, th = px1 - px0, py1 - py0

    font_path = next(
        p for p in [
            r"C:\Windows\Fonts\STXINWEI.TTF",
            r"C:\Windows\Fonts\STXINGKA.TTF",
            r"C:\Windows\Fonts\SIMLI.TTF",
            r"C:\Windows\Fonts\simkai.ttf",
        ] if Path(p).exists()
    )
    font = ImageFont.truetype(font_path, int(min(tw, th) * 0.72))

    tile_bc = Image.new("RGBA", (tw, th), (122, 18, 24, 255))
    dr = ImageDraw.Draw(tile_bc)
    pad1 = max(8, tw // 28)
    pad2 = pad1 + max(10, tw // 26)
    dr.rectangle([pad1, pad1, tw - 1 - pad1, th - 1 - pad1], outline=(210, 166, 70, 255), width=max(5, tw // 64))
    dr.rectangle([pad2, pad2, tw - 1 - pad2, th - 1 - pad2], outline=(168, 122, 46, 255), width=max(3, tw // 110))
    c_sz = max(14, tw // 18)
    for cx, cy in [(pad2, pad2), (tw - 1 - pad2 - c_sz, pad2), (pad2, th - 1 - pad2 - c_sz), (tw - 1 - pad2 - c_sz, th - 1 - pad2 - c_sz)]:
        dr.rectangle([cx, cy, cx + c_sz, cy + c_sz], outline=(216, 178, 84, 255), width=max(2, tw // 140))

    bbox = dr.textbbox((0, 0), "福", font=font)
    gw, gh = bbox[2] - bbox[0], bbox[3] - bbox[1]
    tx = (tw - gw) // 2 - bbox[0]
    ty = (th - gh) // 2 - bbox[1]
    dr.text((tx + 5, ty + 6), "福", font=font, fill=(58, 10, 12, 255))
    dr.text((tx, ty), "福", font=font, fill=(216, 180, 88, 255), stroke_width=max(2, tw // 155), stroke_fill=(216, 180, 88, 255))
    bc[py0:py1, px0:px1] = np.array(tile_bc, dtype=np.uint8)

    tile_em = Image.new("RGBA", (tw, th), (18, 2, 3, 255))
    dre = ImageDraw.Draw(tile_em)
    dre.rectangle([pad1, pad1, tw - 1 - pad1, th - 1 - pad1], outline=(112, 74, 18, 255), width=max(4, tw // 80))
    dre.text((tx, ty), "福", font=font, fill=(168, 112, 28, 255), stroke_width=max(2, tw // 155), stroke_fill=(168, 112, 28, 255))
    em[py0:py1, px0:px1] = np.array(tile_em, dtype=np.uint8)
    print(f"  Painted imperial golden '福' (blessing!) metro emblem using {Path(font_path).name} ({tw}x{th} px)")

def main():
    uv = json.loads(UV_PATH.read_text(encoding="utf8"))
    bc_im = Image.open(ART / "WhaleBayCity_BaseColor.png").convert("RGBA")
    mm_im = Image.open(ART / "WhaleBayCity_MaskMap.png").convert("RGBA")
    em_im = Image.open(ART / "WhaleBayCity_Emissive.png").convert("RGBA")
    nm_im = Image.open(ART / "WhaleBayCity_Normal.png").convert("RGBA")

    # 1. Resize mascot 'girl' region from 1632x1632 -> 1408x1408 cleanly to open 680k px of dedicated paving/building strips!
    for im_obj, fill in [(bc_im, (96, 100, 108, 255)), (mm_im, (0, 0, 0, 42)), (em_im, (0, 0, 0, 255)), (nm_im, (128, 128, 255, 255))]:
        girl_crop = im_obj.crop((0, 0, 1632, 1632)).resize((1408, 1408), Image.Resampling.LANCZOS)
        # Clear freed L-strip cleanly before pasting 1408x1408 girl
        ImageDraw.Draw(im_obj).rectangle([0, 0, 1631, 1631], fill=fill)
        im_obj.paste(girl_crop, (0, 0))
    uv["girl"] = [0.0, round(1.0 - 1408 / H, 8), round(1408 / W, 8), 1.0]

    bc = np.array(bc_im, dtype=np.uint8)
    mm = np.array(mm_im, dtype=np.uint8)
    em = np.array(em_im, dtype=np.uint8)
    nm = np.array(nm_im, dtype=np.uint8)

    # 2. Soft HDR albedo shoulder globally
    bc[..., :3] = soft_hdr_shoulder(bc[..., :3], knee=204.0, ceiling=216.0)

    # 3. Replace metro 'M' with imperial golden '福' (福气的福!)
    draw_metro_fu_blessing(bc, em, uv["metro"])

    # 4. Paint 12 crisp 216x216 architectural textures (4 paving tiles + 8 regional walls/roofs) + Normal maps!
    NEW_TEX = [
        # Right vertical strip (x=1412..1628)
        ("tile_granite",   (1412,    4, 1628,  220), gen_tile_granite(216)),
        ("tile_promenade", (1412,  228, 1628,  444), gen_tile_promenade(216)),
        ("tile_garden",    (1412,  452, 1628,  668), gen_tile_garden(216)),
        ("tile_transit",   (1412,  676, 1628,  892), gen_tile_transit(216)),
        ("wall_huizhou",   (1412,  900, 1628, 1116), gen_wall_huizhou(216)),
        ("wall_qingzhuan", (1412, 1124, 1628, 1340), gen_wall_qingzhuan(216)),
        ("tile_daiwa",     (1412, 1348, 1628, 1564), gen_tubular_roof(216, (72, 80, 90), (42, 48, 56), gloss=46)),
        # Bottom horizontal strip (y=1412..1628)
        ("tile_jade_roof", (   4, 1412,  220, 1628), gen_tubular_roof(216, (66, 134, 108), (34, 82, 66), gloss=74)),
        ("tile_minnan",    ( 228, 1412,  444, 1628), gen_tubular_roof(216, (176, 86, 52), (118, 48, 28), gloss=54)),
        ("wall_minnan",    ( 452, 1412,  668, 1628), gen_wall_minnan(216)),
        ("wood_bashu",     ( 676, 1412,  892, 1628), gen_wood_bashu(216)),
        ("relief_granite", ( 900, 1412, 1116, 1628), gen_relief_granite(216)),
    ]
    for key, (x0, y0, x1, y1), (t_bc, t_nm, gloss) in NEW_TEX:
        bc[y0:y1, x0:x1] = t_bc
        nm[y0:y1, x0:x1] = t_nm
        mm[y0:y1, x0:x1] = np.array([0, 0, 0, gloss], dtype=np.uint8)
        em[y0:y1, x0:x1] = np.array([0, 0, 0, 255], dtype=np.uint8)
        uv[key] = px_to_uv(x0, y0, x1, y1, inset=3)
    print(f"  Generated {len(NEW_TEX)} crisp 216x216 architectural paving/wall/roof textures + Normal maps!")

    # 5. Update core stone/jade swatches so secondary details stay cohesive & glare-free
    SWATCHES = {
        "stone":   ((106, 111, 118), 6.5),
        "paver":   ((82,  88,  97),  5.5),
        "walk":    ((156, 145, 130), 5.5),
        "edge":    ((60,  65,  73),  4.5),
        "pearl":   ((158, 150, 138), 5.0),
        "ice":     ((106, 114, 124), 4.5),
        "snow":    ((192, 189, 182), 3.0),
        "cut":     ((86,  91,  99),  4.5),
        "ivory":   ((198, 190, 174), 3.5),
        "celadon": ((118, 168, 146), 4.5),
        "jade":    ((62,  122, 98),  4.5),
        "agate":   ((42,  86,  72),  4.0),
    }
    for key, (rgb, grain) in SWATCHES.items():
        u0, v0, u1, v1 = uv[key]
        px0, px1 = max(0, int(round(u0 * W)) - 3), min(W, int(round(u1 * W)) + 3)
        py0, py1 = max(0, int(round((1.0 - v1) * H)) - 3), min(H, int(round((1.0 - v0) * H)) + 3)
        paint_swatch_grain(bc, px0, py0, px1, py1, rgb, grain=grain)

    u0, v0, u1, v1 = uv["marble"]
    px0, px1 = int(round(u0 * W)), int(round(u1 * W))
    py0, py1 = int(round((1.0 - v1) * H)), int(round((1.0 - v0) * H))
    mb = bc[py0:py1, px0:px1, :3].astype(np.float32)
    mb[..., 0] *= 0.85; mb[..., 1] *= 0.82; mb[..., 2] *= 0.77
    bc[py0:py1, px0:px1, :3] = np.clip(np.rint(mb), 0, 255).astype(np.uint8)

    # 6. MaskMap: ZERO Clearcoat (G=0) & B=0 everywhere!
    mm[..., 1] = 0
    mm[..., 2] = 0
    mm[..., 0] = np.clip(np.rint(mm[..., 0].astype(np.float32) * 0.78), 0, 165).astype(np.uint8)
    mm[..., 3] = np.clip(np.rint(mm[..., 3].astype(np.float32) * 0.58), 24, 138).astype(np.uint8)
    # Restore exact gloss on our 12 new patches
    for key, (x0, y0, x1, y1), (_, _, gloss) in NEW_TEX:
        mm[y0:y1, x0:x1] = np.array([0, 0, 0, gloss], dtype=np.uint8)
    for key, gloss in {
        "girl": 42, "stone": 34, "paver": 36, "walk": 40, "edge": 38, "pearl": 44, "ice": 42,
        "snow": 34, "asphalt": 30, "track": 32, "cut": 36, "marble": 48, "ivory": 44, "wood": 46,
        "grass": 26, "hedge": 28, "pine": 28, "leaf": 28, "poster": 44, "black": 36,
        "celadon": 74, "jade": 78, "agate": 72,
    }.items():
        u0, v0, u1, v1 = uv[key]
        px0, px1 = max(0, int(round(u0 * W)) - 3), min(W, int(round(u1 * W)) + 3)
        py0, py1 = max(0, int(round((1.0 - v1) * H)) - 3), min(H, int(round((1.0 - v0) * H)) + 3)
        mm[py0:py1, px0:px1] = np.array([0, 0, 0, gloss], dtype=np.uint8)

    for key in ("lacquer", "rosewood", "cinnabar", "wine", "tiles", "timber", "clay", "teal", "stoneblue", "metro", "plaque"):
        u0, v0, u1, v1 = uv[key]
        px0, px1 = max(0, int(round(u0 * W)) - 2), min(W, int(round(u1 * W)) + 2)
        py0, py1 = max(0, int(round((1.0 - v1) * H)) - 2), min(H, int(round((1.0 - v0) * H)) + 2)
        mm[py0:py1, px0:px1, 0] = np.minimum(mm[py0:py1, px0:px1, 0], 18)
        mm[py0:py1, px0:px1, 3] = np.minimum(mm[py0:py1, px0:px1, 3], 78)

    # Emissive attenuation
    em[..., :3] = np.clip(np.rint(em[..., :3].astype(np.float32) * 0.78), 0, 195).astype(np.uint8)
    em[..., 3] = 255

    # Save 2K & 512 LOD1/LOD2 maps + updated uv.json!
    Image.fromarray(bc, "RGBA").save(ART / "WhaleBayCity_BaseColor.png")
    Image.fromarray(mm, "RGBA").save(ART / "WhaleBayCity_MaskMap.png")
    Image.fromarray(em, "RGBA").save(ART / "WhaleBayCity_Emissive.png")
    Image.fromarray(nm, "RGBA").save(ART / "WhaleBayCity_Normal.png")
    for slot in ("BaseColor", "ControlMask", "Emissive", "MaskMap", "Normal"):
        src = Image.open(ART / f"WhaleBayCity_{slot}.png").convert("RGBA")
        small = src.resize((512, 512), Image.Resampling.LANCZOS)
        for lod in ("_LOD1", "_LOD2"):
            small.save(ART / f"WhaleBayCity{lod}_{slot}.png")

    UV_PATH.write_text(json.dumps(uv, indent=1) + "\n", encoding="utf8", newline="\n")
    print(f"WhaleBayCity v0.9.0 atlas OK: bright>215={(bc[...,:3].min(-1)>215).mean()*100:.2f}%, G_max={mm[...,1].max()}, A_med={int(np.median(mm[...,3]))}")

if __name__ == "__main__":
    main()

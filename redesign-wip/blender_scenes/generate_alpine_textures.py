"""
Generate seamless painterly-gouache Alpine panoramic strips, mobile portrait vistas,
and localized PL/EN Swiss railway tickets for Scene #4: alpine-train (Bernina Express).

Key painterly techniques:
  - Strictly periodic multi-octave ridged fBm heightfields (seamless X loop!)
  - Per-pixel snow/granite shading driven by terrain slope normal (sun upper-left)
    and snow accumulation curvature — produces authentic Swiss Alps, NOT geometric pyramids!
  - Real Gaussian-blurred moon halo, alpine clouds, chalet window glow & rail lanterns
  - Organic layered spruce trees with slight irregular bough taper & snow frosting
  - Full Unicode TTF fonts (/usr/share/fonts/TTF/DejaVuSerif*.ttf & LiberationMono*.ttf)

Outputs into ../ttt-redesign-preview/assets/scenes/alpine/:
  - alpine-far-light.webp    (1600x640 RGB, seamless X)
  - alpine-far-dark.webp     (1600x640 RGB, seamless X)
  - alpine-mid-light.webp    (2000x640 RGBA transparent sky, seamless X)
  - alpine-mid-dark.webp     (2000x640 RGBA transparent sky, seamless X)
  - alpine-mobile-light.webp (800x1200 RGB, ~25-35 KB)
  - alpine-mobile-dark.webp  (800x1200 RGB, ~25-35 KB)
  - ticket-pl.webp           (560x300 RGB, pure #ffffff bg for multiply blend)
  - ticket-en.webp           (560x300 RGB, pure #ffffff bg for multiply blend)
"""

import math
import os
import random
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "alpine")
)
os.makedirs(OUT_DIR, exist_ok=True)


# ---------------------------------------------------------------------------
# Helpers: Periodic fBm, gradients, fonts, wrapping
# ---------------------------------------------------------------------------

def hex_rgb(h):
    h = h.lstrip("#")
    return (int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16))


def periodic_fbm_1d(w, seed=1, octaves=6, base_freq=2, persistence=0.52):
    """Strictly periodic 1D fBm on [0, w) in [-1, 1]."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 2.0 * math.pi, w, endpoint=False)
    y = np.zeros(w, dtype=np.float64)
    amp = 1.0
    freq = base_freq
    norm = 0.0
    for _ in range(octaves):
        ph1 = rng.uniform(0.0, 2.0 * math.pi)
        ph2 = rng.uniform(0.0, 2.0 * math.pi)
        y += amp * (0.65 * np.sin(freq * x + ph1) + 0.35 * np.cos((freq + 1) * x + ph2))
        norm += amp
        amp *= persistence
        freq *= 2
    return y / max(norm, 1e-6)


def periodic_ridged_1d(w, seed=1, octaves=6, base_freq=3, persistence=0.54):
    """Strictly periodic sharp alpine ridge profile in [0, 1]."""
    rng = np.random.default_rng(seed)
    x = np.linspace(0.0, 2.0 * math.pi, w, endpoint=False)
    y = np.zeros(w, dtype=np.float64)
    amp = 1.0
    freq = base_freq
    norm = 0.0
    for _ in range(octaves):
        ph = rng.uniform(0.0, 2.0 * math.pi)
        s = 1.0 - np.abs(np.sin(freq * x * 0.5 + ph))
        s = s ** 1.65
        y += amp * s
        norm += amp
        amp *= persistence
        freq *= 2
    out = y / max(norm, 1e-6)
    out = (out - out.min()) / max(out.max() - out.min(), 1e-6)
    return out


def periodic_2d_noise(h, w, seed=1, fx=8, fy=6):
    """Smooth tileable-in-X 2D noise in [0, 1]."""
    rng = np.random.default_rng(seed)
    grid = rng.standard_normal((fy, fx)).astype(np.float32)
    # Pad horizontally by wrapping columns so resize blurs seamlessly across X=0/W
    ext = np.concatenate([grid[:, -2:], grid, grid[:, :2]], axis=1)
    im = Image.fromarray(np.clip((ext * 0.25 + 0.5) * 255.0, 0, 255).astype(np.uint8), "L")
    tile_w = int(round(w * ((fx + 4) / fx)))
    up = np.asarray(im.resize((tile_w, h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    x0 = int(round(w * (2.0 / fx)))
    return up[:, x0 : x0 + w]


def make_sky_gradient(w, h, top_hex, mid_hex, bot_hex, mid_pos=0.55):
    top = np.array(hex_rgb(top_hex), dtype=np.float32)
    mid = np.array(hex_rgb(mid_hex), dtype=np.float32)
    bot = np.array(hex_rgb(bot_hex), dtype=np.float32)
    ts = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    out = np.zeros((h, w, 3), dtype=np.float32)
    m1 = ts <= mid_pos
    t1 = np.clip(ts / max(mid_pos, 1e-4), 0.0, 1.0)
    t2 = np.clip((ts - mid_pos) / max(1.0 - mid_pos, 1e-4), 0.0, 1.0)
    for c in range(3):
        out[:, :, c] = np.where(m1, top[c] + (mid[c] - top[c]) * t1, mid[c] + (bot[c] - mid[c]) * t2)
    return out


def add_gouache_grain(img_arr, strength=2.6, seed=7):
    n1 = periodic_2d_noise(img_arr.shape[0], img_arr.shape[1], seed=seed, fx=64, fy=28)
    n2 = periodic_2d_noise(img_arr.shape[0], img_arr.shape[1], seed=seed + 100, fx=160, fy=64)
    grain = ((n1 * 0.55 + n2 * 0.45) - 0.5) * 2.0 * strength
    if img_arr.shape[2] == 4:
        img_arr[:, :, :3] = np.clip(img_arr[:, :, :3] + grain[:, :, None], 0, 255)
    else:
        img_arr[:, :, :] = np.clip(img_arr[:, :, :] + grain[:, :, None], 0, 255)
    return img_arr


def wrap_draw(w, fn):
    for dx in (-w, 0, w):
        fn(dx)


def load_font(size, bold=False, mono=False):
    if mono:
        paths = [
            "/usr/share/fonts/liberation/LiberationMono-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationMono-Regular.ttf",
            "/usr/share/fonts/TTF/DejaVuSansMono-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSansMono.ttf",
            "/usr/share/fonts/TTF/JetBrainsMonoNL-Medium.ttf",
        ]
    else:
        paths = [
            "/usr/share/fonts/TTF/DejaVuSerif-Bold.ttf" if bold else "/usr/share/fonts/TTF/DejaVuSerif.ttf",
            "/usr/share/fonts/liberation/LiberationSerif-Bold.ttf" if bold else "/usr/share/fonts/liberation/LiberationSerif-Regular.ttf",
        ]
    for p in paths:
        if os.path.isfile(p):
            return ImageFont.truetype(p, size)
    raise FileNotFoundError(f"No TTF font found among {paths}")


# ---------------------------------------------------------------------------
# Painterly Gouache Mountain Range (Slope-shaded snow & granite heightfield)
# ---------------------------------------------------------------------------

def render_mountain_range(
    base_rgba,
    ridge_y,
    snow_lit,
    snow_shd,
    rock_lit,
    rock_shd,
    mist_col,
    mist_bottom=0.55,
    mist_top=0.04,
    seed=10,
    crag_scale=1.0,
):
    """
    Paint an organic Swiss-Alps mountain range extending smoothly to the bottom
    of base_rgba. Uses true 2D oblique ridge-normal shading + soft granite bands
    (zero vertical seam jumps, zero geometric triangles).
    """
    w, h = base_rgba.size
    arr = np.asarray(base_rgba, dtype=np.float32)

    ys = np.arange(h, dtype=np.float64)[:, None]
    ry = ridge_y[None, :]
    depth = ys - ry
    mask = depth >= 0.0
    d_norm = np.clip(depth / max(h * 0.45, 1.0), 0.0, 1.6)

    # Smooth ridge heightfield: at each depth row below the crest, convolve ridge_y
    # with a wider window so sharp peaks naturally flare into broad triangular massif slopes!
    # We compute 4 Gaussian/box-blurred scales of ridge_y and blend them by depth.
    def blur_periodic(arr1d, k):
        k = max(3, int(k) | 1)
        pad = k // 2
        ext = np.concatenate([arr1d[-pad:], arr1d, arr1d[:pad]])
        ker = np.hanning(k + 2)[1:-1]
        ker /= ker.sum()
        return np.convolve(ext, ker, mode="valid")

    scales = [11, 35, 85, 165]
    blurred_slopes = []
    for sc in scales:
        b = blur_periodic(ridge_y, sc)
        sl = np.roll(b, -6) - np.roll(b, 6)
        blurred_slopes.append(sl)

    # Smoothly interpolate slope scale with depth below ridge (sharp near peak, broad near valley)
    t_s = np.clip(depth / 190.0, 0.0, 1.0) * (len(scales) - 1)
    idx0 = np.floor(t_s).astype(np.int32)
    idx1 = np.minimum(idx0 + 1, len(scales) - 1)
    frac = t_s - idx0
    slope_stack = np.stack(blurred_slopes, axis=0)  # (4, W)
    cols = np.arange(w)[None, :]
    smooth_slope = slope_stack[idx0, cols] * (1.0 - frac) + slope_stack[idx1, cols] * frac

    # Organic painterly facet noise (smooth diagonally-shifted clouds of light & rock)
    n_broad = periodic_2d_noise(h, w, seed=seed, fx=max(6, int(w / 190)), fy=6)
    n_mid = periodic_2d_noise(h, w, seed=seed + 17, fx=max(14, int(w / 80)), fy=11)
    n_fine = periodic_2d_noise(h, w, seed=seed + 37, fx=max(28, int(w / 38)), fy=20)

    # Add gentle diagonal warp using n_mid so sunlit/shadow borders bend like real arêtes
    lit_factor = 1.0 / (1.0 + np.exp(smooth_slope * 0.22))
    lit_factor = np.clip(
        lit_factor + (n_broad - 0.5) * 0.44 + (n_mid - 0.5) * 0.34 + (n_fine - 0.5) * 0.16,
        0.0, 1.0,
    )
    lit_crisp = np.clip((lit_factor - 0.47) * 2.4 + 0.5, 0.0, 1.0)

    # Exposed slate/granite ribs on steeper faces & mid-elevation bands
    steepness = np.clip(np.abs(smooth_slope) * 0.048 + (n_mid - 0.48) * 0.90 * crag_scale, 0.0, 1.0)
    snow_mask = np.clip(
        0.92 - steepness * 0.72 - np.clip(d_norm - 0.24, 0.0, 1.0) * 0.22 + (n_broad - 0.44) * 0.34,
        0.0, 1.0,
    )
    crest_snow = np.exp(-np.clip(depth, 0.0, 44.0) / 18.0) * 0.75
    snow_mask = np.clip(snow_mask + crest_snow, 0.0, 1.0)
    snow_mask = np.clip((snow_mask - 0.36) * 2.2 + 0.5, 0.0, 1.0)

    sl = np.array(snow_lit, dtype=np.float32)
    ss = np.array(snow_shd, dtype=np.float32)
    rl = np.array(rock_lit, dtype=np.float32)
    rs = np.array(rock_shd, dtype=np.float32)
    mc = np.array(mist_col, dtype=np.float32)

    mist_t = np.clip(mist_top + (mist_bottom - mist_top) * np.clip(d_norm * 1.12, 0.0, 1.0) ** 1.4, 0.0, 0.88)
    strata = ((n_fine - 0.5) * 9.0).astype(np.float32)

    edge_a = np.clip(depth / 1.8, 0.0, 1.0)
    for c in range(3):
        lit_col = sl[c] * snow_mask + rl[c] * (1.0 - snow_mask)
        shd_col = ss[c] * snow_mask + rs[c] * (1.0 - snow_mask)
        mcol = lit_col * lit_crisp + shd_col * (1.0 - lit_crisp) + strata * (0.45 + 0.55 * (1.0 - snow_mask))
        mcol = mcol * (1.0 - mist_t) + mc[c] * mist_t
        arr[:, :, c] = np.where(mask, arr[:, :, c] * (1.0 - edge_a) + mcol * edge_a, arr[:, :, c])
    arr[:, :, 3] = np.where(mask, np.maximum(arr[:, :, 3], edge_a * 255.0), arr[:, :, 3])
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")


def paint_soft_clouds(base_img, dark=False):
    w, h = base_img.size
    # Build grayscale alpha mask so GaussianBlur NEVER mixes with transparent black!
    mask_l = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask_l)
    specs = [
        (0.11, 0.17, 220, 26),
        (0.36, 0.12, 270, 30),
        (0.62, 0.21, 200, 22),
        (0.84, 0.14, 240, 26),
    ]
    for u, v, cw, ch in specs:
        cx, cy = u * w, v * h
        def _dr(dx):
            for ox, oy, sx, sy, val in (
                (0.0, -0.06, 0.58, 0.72, 195),
                (-0.30, 0.10, 0.44, 0.54, 155),
                (0.32, 0.12, 0.46, 0.52, 155),
                (-0.12, -0.24, 0.36, 0.58, 175),
                (0.15, -0.18, 0.38, 0.54, 175),
            ):
                x0 = cx + dx + ox * cw - sx * cw * 0.5
                y0 = cy + oy * ch - sy * ch * 0.5
                d.ellipse([x0, y0, x0 + sx * cw, y0 + sy * ch], fill=val)
        wrap_draw(w, _dr)

    pad = 48
    padded = Image.new("L", (w + pad * 2, h), 0)
    padded.paste(mask_l.crop((w - pad, 0, w, h)), (0, 0))
    padded.paste(mask_l, (pad, 0))
    padded.paste(mask_l.crop((0, 0, pad, h)), (w + pad, 0))
    blurred = padded.filter(ImageFilter.GaussianBlur(radius=11.0)).crop((pad, 0, pad + w, h))

    cloud_rgb = (250, 252, 255) if not dark else (68, 92, 128)
    opacity = 0.72 if not dark else 0.24
    alpha_arr = (np.asarray(blurred, dtype=np.float32) * opacity).astype(np.uint8)
    cloud_rgba = Image.new("RGBA", (w, h), cloud_rgb + (0,))
    cloud_rgba.putalpha(Image.fromarray(alpha_arr, "L"))
    base_img.alpha_composite(cloud_rgba)


def paint_moon_and_stars(base_img, w, h, moon_u=0.68, moon_v=0.20, wrap=True):
    rng = random.Random(42)
    sd = ImageDraw.Draw(base_img, "RGBA")
    for _ in range(160):
        sx = rng.uniform(0, w)
        sy = rng.uniform(8, h * 0.46)
        r = rng.choice([0.7, 0.9, 1.1, 1.4, 1.8])
        alpha = rng.randint(90, 235)
        col = (242, 246, 255, alpha) if rng.random() > 0.28 else (255, 232, 194, alpha)
        if wrap:
            wrap_draw(w, lambda dx: sd.ellipse([sx + dx - r, sy - r, sx + dx + r, sy + r], fill=col))
        else:
            sd.ellipse([sx - r, sy - r, sx + r, sy + r], fill=col)

    mx, my = w * moon_u, h * moon_v
    halo = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([mx - 62, my - 62, mx + 62, my + 62], fill=(176, 206, 248, 86))
    hd.ellipse([mx - 36, my - 36, mx + 36, my + 36], fill=(215, 230, 252, 118))
    halo = halo.filter(ImageFilter.GaussianBlur(radius=22.0))
    base_img.alpha_composite(halo)

    # Crisp soft crescent moon
    moon = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    md = ImageDraw.Draw(moon)
    md.ellipse([10, 10, 54, 54], fill=(246, 247, 236, 250))
    # Cut crescent using destination-out alpha mask
    cut = Image.new("L", (64, 64), 255)
    cd = ImageDraw.Draw(cut)
    cd.ellipse([20, 4, 62, 46], fill=0)
    alpha = np.minimum(np.asarray(moon)[:, :, 3], np.asarray(cut))
    m_arr = np.asarray(moon).copy()
    m_arr[:, :, 3] = alpha
    moon = Image.fromarray(m_arr, "RGBA").filter(ImageFilter.GaussianBlur(radius=0.5))
    base_img.alpha_composite(moon, (int(mx - 32), int(my - 32)))


def generate_far_strip(dark=False):
    w, h = 1600, 640
    if not dark:
        sky = make_sky_gradient(w, h, "#8cb4dc", "#bcd4ea", "#dde8f2", mid_pos=0.50)
    else:
        sky = make_sky_gradient(w, h, "#0a1324", "#152642", "#23395d", mid_pos=0.54)

    sky = add_gouache_grain(sky, strength=2.4, seed=11 if not dark else 12)
    img = Image.fromarray(sky.astype(np.uint8), "RGB").convert("RGBA")

    if dark:
        paint_moon_and_stars(img, w, h, moon_u=0.68, moon_v=0.19, wrap=True)
    paint_soft_clouds(img, dark=dark)

    # Distant high glacier silhouette (soft aerial haze)
    r1 = periodic_ridged_1d(w, seed=103, octaves=6, base_freq=4, persistence=0.52)
    f1 = periodic_fbm_1d(w, seed=104, octaves=4, base_freq=2)
    ridge_back = 315.0 - 115.0 * r1 - 28.0 * f1

    # Foreground iconic jagged Alps (Bernina / Matterhorn ridge)
    r2 = periodic_ridged_1d(w, seed=207, octaves=6, base_freq=5, persistence=0.55)
    f2 = periodic_fbm_1d(w, seed=208, octaves=4, base_freq=3)
    # Add two prominent grand horns gently shaped with broad Gaussian envelopes (periodic!)
    xs = np.arange(w, dtype=np.float64)
    def wrap_bump(u, amp, sigma):
        d = np.abs(xs - u * w)
        d = np.minimum(d, w - d)
        return amp * np.exp(-(d / sigma) ** 2.0)

    ridge_hero = (
        398.0
        - 138.0 * r2
        - 22.0 * f2
        - wrap_bump(0.28, 86.0, 125.0)
        - wrap_bump(0.74, 72.0, 138.0)
    )

    if not dark:
        img = render_mountain_range(
            img, ridge_back,
            snow_lit=hex_rgb("#d6e4f2"), snow_shd=hex_rgb("#8eaec9"),
            rock_lit=hex_rgb("#708aa8"), rock_shd=hex_rgb("#516d8c"),
            mist_col=hex_rgb("#c8daeb"), mist_bottom=0.60, mist_top=0.18,
            seed=31, crag_scale=0.65,
        )
        img = render_mountain_range(
            img, ridge_hero,
            snow_lit=hex_rgb("#eef2f6"), snow_shd=hex_rgb("#6586aa"),
            rock_lit=hex_rgb("#48607a"), rock_shd=hex_rgb("#283d59"),
            mist_col=hex_rgb("#cedde9"), mist_bottom=0.46, mist_top=0.04,
            seed=52, crag_scale=1.12,
        )
    else:
        img = render_mountain_range(
            img, ridge_back,
            snow_lit=hex_rgb("#5e789f"), snow_shd=hex_rgb("#2e4466"),
            rock_lit=hex_rgb("#314669"), rock_shd=hex_rgb("#1c2b46"),
            mist_col=hex_rgb("#1f3354"), mist_bottom=0.72, mist_top=0.26,
            seed=31, crag_scale=0.65,
        )
        img = render_mountain_range(
            img, ridge_hero,
            snow_lit=hex_rgb("#a8c0dd"), snow_shd=hex_rgb("#405a80"),
            rock_lit=hex_rgb("#354b6e"), rock_shd=hex_rgb("#132037"),
            mist_col=hex_rgb("#1b2e4d"), mist_bottom=0.60, mist_top=0.06,
            seed=52, crag_scale=1.08,
        )

    # Gentle atmospheric valley mist band along bottom horizon
    arr = np.asarray(img, dtype=np.float32)
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    band = np.exp(-((ys - 0.80) / 0.16) ** 2) * (0.44 if not dark else 0.32)
    mc = np.array(hex_rgb("#e8eff4") if not dark else hex_rgb("#1e3150"), dtype=np.float32)
    for c in range(3):
        arr[:, :, c] = arr[:, :, c] * (1.0 - band) + mc[c] * band
    arr = add_gouache_grain(arr, strength=1.8, seed=91 if not dark else 92)
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA").convert("RGB")
    # Subtle painterly cohesion polish
    out = out.filter(ImageFilter.GaussianBlur(radius=0.35))

    fname = "alpine-far-dark.webp" if dark else "alpine-far-light.webp"
    path = os.path.join(OUT_DIR, fname)
    out.save(path, "WEBP", quality=82, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


# ---------------------------------------------------------------------------
# Mid Layer: Seamless Snowy Hills, Stone Viaduct, Chalets & Lush Spruces
# ---------------------------------------------------------------------------

def draw_spruce_tree(draw, w, cx, base_y, tree_h, tree_w, colors, dark=False, snow_cap=True, seed=0):
    dark_col, mid_col, lit_col, snow_col, trunk_col = colors
    rng = random.Random(seed)

    def _draw(dx):
        x = cx + dx
        tw = max(2.2, tree_w * 0.11)
        draw.rectangle([x - tw * 0.5, base_y - tree_h * 0.14, x + tw * 0.5, base_y + 4], fill=trunk_col + (255,))
        tiers = 6
        for i in range(tiers):
            t0 = i / tiers
            t1 = (i + 1) / tiers
            y_bot = base_y - tree_h * (0.09 + t0 * 0.72)
            y_top = base_y - tree_h * (0.26 + t1 * 0.74)
            hw_l = tree_w * 0.5 * (1.0 - t0 * 0.76) * rng.uniform(0.92, 1.08)
            hw_r = tree_w * 0.5 * (1.0 - t0 * 0.76) * rng.uniform(0.92, 1.08)
            droop = tree_h * rng.uniform(0.015, 0.035)
            # Dark shadow side
            pts = [
                (x, y_top),
                (x + hw_r, y_bot + droop),
                (x + hw_r * 0.52, y_bot - tree_h * 0.015),
                (x + hw_r * 0.18, y_bot + tree_h * 0.02),
                (x - hw_l * 0.25, y_bot - tree_h * 0.015),
                (x - hw_l, y_bot + droop * 0.9),
            ]
            draw.polygon(pts, fill=dark_col + (255,))
            # Lit left half
            lpts = [
                (x, y_top),
                (x, y_bot + tree_h * 0.018),
                (x - hw_l * 0.40, y_bot - tree_h * 0.018),
                (x - hw_l, y_bot + droop * 0.9),
            ]
            draw.polygon(lpts, fill=mid_col + (255,))
            hpts = [
                (x, y_top + 1.5),
                (x - hw_l * 0.14, y_bot - tree_h * 0.01),
                (x - hw_l * 0.58, y_bot + droop * 0.2),
            ]
            draw.polygon(hpts, fill=lit_col + (195,))
            # Subtle irregular snow tuft along upper bough
            if snow_cap:
                sa = 218 if not dark else 140
                spts_l = [
                    (x, y_top),
                    (x - hw_l * 0.80, y_bot - (y_bot - y_top) * 0.15),
                    (x - hw_l * 0.46, y_bot - (y_bot - y_top) * 0.30),
                    (x - hw_l * 0.05, y_top + (y_bot - y_top) * 0.36),
                ]
                draw.polygon(spts_l, fill=snow_col + (sa,))
                if i >= 2:
                    spts_r = [
                        (x, y_top),
                        (x + hw_r * 0.46, y_bot - (y_bot - y_top) * 0.36),
                        (x + hw_r * 0.20, y_top + (y_bot - y_top) * 0.38),
                    ]
                    draw.polygon(spts_r, fill=snow_col + (int(sa * 0.50),))

    wrap_draw(w, _draw)


def draw_swiss_chalet(draw, glow_draw, w, cx, base_y, scale=1.0, dark=False):
    cw = 68 * scale
    ch = 36 * scale
    roof_h = 24 * scale
    overhang = 10 * scale

    wall_lit = hex_rgb("#9a6c45") if not dark else hex_rgb("#352825")
    wall_shd = hex_rgb("#5e3f28") if not dark else hex_rgb("#211819")
    roof_snow = hex_rgb("#f4f6f8") if not dark else hex_rgb("#7890ad")
    roof_edge = hex_rgb("#483121") if not dark else hex_rgb("#1c1516")
    win_glow = hex_rgb("#f8c25d") if not dark else hex_rgb("#ffd67c")
    win_frame = hex_rgb("#3e2a1d") if not dark else hex_rgb("#191314")

    def _draw(dx):
        x = cx + dx
        chx = x + cw * 0.22
        draw.rectangle([chx, base_y - ch - roof_h - 8 * scale, chx + 9 * scale, base_y - ch - 4 * scale], fill=hex_rgb("#5c5a5c") + (255,))
        smoke_col = (242, 246, 250, 115) if not dark else (140, 158, 185, 62)
        for sx, sy, sr in ((4, -14, 6), (11, -24, 9), (20, -35, 11)):
            draw.ellipse([
                chx + sx * scale - sr * scale, base_y - ch - roof_h + sy * scale - sr * scale * 0.65,
                chx + sx * scale + sr * scale, base_y - ch - roof_h + sy * scale + sr * scale * 0.65,
            ], fill=smoke_col)

        draw.rectangle([x - cw * 0.52, base_y - 6 * scale, x + cw * 0.52, base_y + 4 * scale], fill=(hex_rgb("#7c8085") if not dark else hex_rgb("#2a3240")) + (255,))
        front = [
            (x - cw * 0.5, base_y - 6 * scale),
            (x - cw * 0.5, base_y - ch),
            (x, base_y - ch - roof_h * 0.90),
            (x + cw * 0.5, base_y - ch),
            (x + cw * 0.5, base_y - 6 * scale),
        ]
        draw.polygon(front, fill=wall_lit + (255,))
        side = [
            (x + cw * 0.5, base_y - 6 * scale),
            (x + cw * 0.5, base_y - ch),
            (x + cw * 0.86, base_y - ch + 3 * scale),
            (x + cw * 0.86, base_y - 5 * scale),
        ]
        draw.polygon(side, fill=wall_shd + (255,))
        # Balcony rail
        draw.line([(x - cw * 0.53, base_y - ch * 0.54), (x + cw * 0.53, base_y - ch * 0.54)], fill=roof_edge + (255,), width=max(2, int(2.4 * scale)))
        for bi in range(-4, 5):
            bx = x + bi * cw * 0.11
            draw.line([(bx, base_y - ch * 0.54), (bx, base_y - ch * 0.42)], fill=roof_edge + (255,), width=max(1, int(1.4 * scale)))

        wins = [
            (x - cw * 0.27, base_y - ch * 0.82, 10 * scale, 9 * scale),
            (x + cw * 0.10, base_y - ch * 0.82, 10 * scale, 9 * scale),
            (x - cw * 0.28, base_y - ch * 0.36, 11 * scale, 9 * scale),
            (x + cw * 0.08, base_y - ch * 0.36, 11 * scale, 9 * scale),
            (x + cw * 0.62, base_y - ch * 0.68, 8 * scale, 8 * scale),
        ]
        for wx, wy, ww, wh in wins:
            if dark and glow_draw is not None:
                glow_draw.ellipse([wx - ww * 1.1, wy - wh * 1.1, wx + ww * 2.1, wy + wh * 2.1], fill=(255, 198, 92, 110))
            draw.rectangle([wx, wy, wx + ww, wy + wh], fill=win_glow + (255,), outline=win_frame + (255,), width=max(1, int(1.4 * scale)))
            draw.line([(wx + ww * 0.5, wy), (wx + ww * 0.5, wy + wh)], fill=win_frame + (220,), width=1)

        roof_poly = [
            (x - cw * 0.5 - overhang, base_y - ch + 5 * scale),
            (x, base_y - ch - roof_h - 4 * scale),
            (x + cw * 0.86 + overhang * 0.7, base_y - ch - roof_h * 0.18 + 3 * scale),
            (x + cw * 0.86 + overhang * 0.7, base_y - ch + 6 * scale),
            (x + cw * 0.5 + overhang * 0.6, base_y - ch + 4 * scale),
            (x, base_y - ch - roof_h + 4 * scale),
            (x - cw * 0.5 - overhang, base_y - ch + 9 * scale),
        ]
        draw.polygon(roof_poly, fill=roof_edge + (255,))
        snow_roof = [
            (x - cw * 0.5 - overhang, base_y - ch + 4 * scale),
            (x, base_y - ch - roof_h - 5 * scale),
            (x + cw * 0.88 + overhang * 0.7, base_y - ch - roof_h * 0.20 + 2 * scale),
            (x + cw * 0.5 + overhang * 0.5, base_y - ch + 2 * scale),
            (x, base_y - ch - roof_h + 1 * scale),
        ]
        draw.polygon(snow_roof, fill=roof_snow + (255,))

    wrap_draw(w, _draw)


def draw_landwasser_viaduct(draw, glow_draw, w, x_start, span_w, deck_y, floor_y, dark=False):
    stone_lit = hex_rgb("#9c958c") if not dark else hex_rgb("#3e4959")
    stone_mid = hex_rgb("#78716b") if not dark else hex_rgb("#2c3645")
    stone_shd = hex_rgb("#4f4a48") if not dark else hex_rgb("#1c2431")
    parapet_snow = hex_rgb("#eef2f6") if not dark else hex_rgb("#6e84a2")
    num_arches = 5
    arch_pitch = span_w / num_arches
    arch_r = arch_pitch * 0.34
    deck_thick = 18

    def _draw(dx):
        xs = x_start + dx
        xe = xs + span_w
        draw.rectangle([xs, deck_y, xe, deck_y + deck_thick], fill=stone_mid + (255,))
        draw.rectangle([xs, deck_y + 2, xe, deck_y + 6], fill=stone_lit + (255,))
        draw.rectangle([xs - 2, deck_y - 4, xe + 2, deck_y + 2], fill=parapet_snow + (255,))
        draw.line([(xs, deck_y - 5), (xe, deck_y - 5)], fill=stone_shd + (255,), width=2)

        for i in range(num_arches + 1):
            px = xs + i * arch_pitch
            pw_top = arch_pitch - arch_r * 2.0
            pier_pts = [
                (px - pw_top * 0.5, deck_y + deck_thick - 1),
                (px + pw_top * 0.5, deck_y + deck_thick - 1),
                (px + pw_top * 0.68, floor_y),
                (px - pw_top * 0.68, floor_y),
            ]
            draw.polygon(pier_pts, fill=stone_mid + (255,))
            draw.polygon([
                (px - pw_top * 0.5, deck_y + deck_thick),
                (px - pw_top * 0.18, deck_y + deck_thick),
                (px - pw_top * 0.24, floor_y),
                (px - pw_top * 0.68, floor_y),
            ], fill=stone_lit + (245,))
            draw.polygon([
                (px + pw_top * 0.24, deck_y + deck_thick),
                (px + pw_top * 0.5, deck_y + deck_thick),
                (px + pw_top * 0.68, floor_y),
                (px + pw_top * 0.28, floor_y),
            ], fill=stone_shd + (235,))

            if dark and i in (1, 3, 5):
                if glow_draw is not None:
                    glow_draw.ellipse([px - 14, deck_y - 20, px + 14, deck_y + 8], fill=(255, 206, 110, 120))
                draw.ellipse([px - 2.4, deck_y - 9, px + 2.4, deck_y - 4.2], fill=(255, 228, 158, 255))

        for i in range(num_arches):
            acx = xs + (i + 0.5) * arch_pitch
            acy = deck_y + deck_thick + arch_r + 6
            for side in (-1, 1):
                pts = [(acx + side * arch_r, deck_y + deck_thick - 1), (acx, deck_y + deck_thick - 1)]
                for step in range(11):
                    ang = math.pi * 0.5 * (1.0 - step / 10.0)
                    pts.append((acx + side * math.sin(ang) * arch_r, acy - math.cos(ang) * arch_r))
                draw.polygon(pts, fill=stone_mid + (255,))
            draw.arc([acx - arch_r, acy - arch_r, acx + arch_r, acy + arch_r], 180, 360, fill=stone_shd + (255,), width=4)

    wrap_draw(w, _draw)


def generate_mid_strip(dark=False):
    w, h = 2000, 640
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    glow_draw = ImageDraw.Draw(glow, "RGBA") if dark else None

    xs = np.linspace(0.0, 2.0 * math.pi, w, endpoint=False)
    back_hill = 412.0 + 26.0 * np.sin(2 * xs + 0.3) + 15.0 * np.sin(3 * xs + 1.9) + 7.0 * np.sin(5 * xs + 0.8)
    hill_back_col = hex_rgb("#c8d9e9") if not dark else hex_rgb("#2c3f5c")
    hill_back_shd = hex_rgb("#92b0cc") if not dark else hex_rgb("#1c2b42")
    draw.polygon([(0, h)] + [(x, float(back_hill[x])) for x in range(0, w, 3)] + [(w - 1, float(back_hill[-1])), (w - 1, h)], fill=hill_back_col + (255,))
    draw.polygon([(0, h)] + [(x, float(back_hill[x] + 24 + 8 * math.sin(2 * math.pi * 4 * x / w))) for x in range(0, w, 3)] + [(w - 1, h)], fill=hill_back_shd + (255,))

    draw_landwasser_viaduct(draw, glow_draw, w, x_start=860, span_w=470, deck_y=342, floor_y=545, dark=dark)

    far_spruce_cols = (
        (hex_rgb("#1f3734"), hex_rgb("#2a4b45"), hex_rgb("#3b625a"), hex_rgb("#dae6f0"), hex_rgb("#3b2f28"))
        if not dark else
        (hex_rgb("#0d1c23"), hex_rgb("#142830"), hex_rgb("#213c46"), hex_rgb("#506987"), hex_rgb("#1b1718"))
    )
    rng = random.Random(2024)
    for i in range(66):
        tx = ((i / 66.0) * w + rng.uniform(-12, 12)) % w
        if 895 < tx < 1295:
            continue
        ty = float(back_hill[int(tx) % w]) + rng.uniform(6, 26)
        th = rng.uniform(74, 132)
        draw_spruce_tree(draw, w, tx, ty, th, th * rng.uniform(0.40, 0.50), far_spruce_cols, dark=dark, snow_cap=True, seed=i)

    fore_hill = 468.0 + 14.0 * np.sin(xs + 0.9) + 20.0 * np.sin(2 * xs + 2.2) + 9.0 * np.sin(4 * xs + 1.4)
    fore_lit = hex_rgb("#d6e2ed") if not dark else hex_rgb("#344a69")
    fore_mid = hex_rgb("#96afc9") if not dark else hex_rgb("#1f2e45")
    fore_deep = hex_rgb("#1b302d") if not dark else hex_rgb("#0b1820")

    draw.polygon([(0, h)] + [(x, float(fore_hill[x])) for x in range(0, w, 3)] + [(w - 1, float(fore_hill[-1])), (w - 1, h)], fill=fore_lit + (255,))
    draw.polygon([(0, h)] + [(x, float(fore_hill[x] + 22 + 9 * math.cos(2 * math.pi * 3 * x / w))) for x in range(0, w, 3)] + [(w - 1, h)], fill=fore_mid + (255,))

    for cx, cy, sc in (
        (310, float(fore_hill[310]) + 4, 1.05),
        (1475, float(fore_hill[1475]) + 2, 0.95),
        (1820, float(fore_hill[1820]) + 6, 0.88),
    ):
        draw_swiss_chalet(draw, glow_draw, w, cx, cy, scale=sc, dark=dark)

    near_spruce_cols = (
        (hex_rgb("#162c29"), hex_rgb("#203e39"), hex_rgb("#2f564e"), hex_rgb("#d4e1ec"), hex_rgb("#2d221c"))
        if not dark else
        (hex_rgb("#09141a"), hex_rgb("#102129"), hex_rgb("#1b333d"), hex_rgb("#4a627d"), hex_rgb("#120f10"))
    )
    rng2 = random.Random(777)
    forest_clusters = (
        list(np.linspace(15, 240, 11))
        + list(np.linspace(385, 835, 19))
        + list(np.linspace(1320, 1410, 5))
        + list(np.linspace(1550, 1755, 9))
        + list(np.linspace(1885, 1985, 5))
    )
    for k, base_tx in enumerate(forest_clusters):
        tx = (base_tx + rng2.uniform(-9, 9)) % w
        ty = float(fore_hill[int(tx) % w]) + rng2.uniform(22, 68)
        th = rng2.uniform(128, 214)
        draw_spruce_tree(draw, w, tx, ty, th, th * rng2.uniform(0.38, 0.48), near_spruce_cols, dark=dark, snow_cap=True, seed=1000 + k)

    draw.rectangle([0, h - 54, w, h], fill=fore_deep + (255,))

    if dark:
        # Soft blurred golden light halos behind chalet windows & viaduct lanterns
        glow_blur = glow.filter(ImageFilter.GaussianBlur(radius=9.0))
        composed = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        composed.alpha_composite(img)
        composed.alpha_composite(glow_blur)
        img = composed

    arr = np.asarray(img, dtype=np.float32)
    orig_alpha = arr[:, :, 3].copy()
    # Softly feather bottom 30 px alpha so planeMid blends seamlessly into distant snowy valley
    feather = np.linspace(1.0, 0.0, 30, dtype=np.float32)[:, None]
    orig_alpha[h - 30 : h, :] *= feather
    arr = add_gouache_grain(arr, strength=2.2, seed=29 if not dark else 30)
    arr[:, :, 3] = orig_alpha
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), "RGBA")

    fname = "alpine-mid-dark.webp" if dark else "alpine-mid-light.webp"
    path = os.path.join(OUT_DIR, fname)
    out.save(path, "WEBP", quality=82, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


# ---------------------------------------------------------------------------
# Mobile Portrait Vista (800x1200 RGB, lightweight ~25-35 KB)
# ---------------------------------------------------------------------------

def generate_mobile_vista(dark=False):
    w, h = 800, 1200
    if not dark:
        sky = make_sky_gradient(w, h, "#b6cfe6", "#dae7f2", "#eef2f4", mid_pos=0.45)
    else:
        sky = make_sky_gradient(w, h, "#0a1324", "#152540", "#223659", mid_pos=0.48)
    sky = add_gouache_grain(sky, strength=2.2, seed=55 if not dark else 56)
    img = Image.fromarray(sky.astype(np.uint8), "RGB").convert("RGBA")

    if dark:
        paint_moon_and_stars(img, w, h, moon_u=0.72, moon_v=0.17, wrap=False)
    paint_soft_clouds(img, dark=dark)

    xs = np.arange(w, dtype=np.float64)
    r_m = periodic_ridged_1d(w, seed=312, octaves=6, base_freq=3, persistence=0.55)
    hero_env = np.exp(-((xs - w * 0.50) / 210.0) ** 2) * 195.0
    side_env = np.exp(-((xs - w * 0.14) / 145.0) ** 2) * 85.0 + np.exp(-((xs - w * 0.88) / 155.0) ** 2) * 105.0
    ridge = 640.0 - 155.0 * r_m - hero_env - side_env

    if not dark:
        img = render_mountain_range(
            img, ridge,
            snow_lit=hex_rgb("#f7f4ee"), snow_shd=hex_rgb("#88a5c4"),
            rock_lit=hex_rgb("#687b8f"), rock_shd=hex_rgb("#405672"),
            mist_col=hex_rgb("#e5edf3"), mist_bottom=0.45, mist_top=0.04,
            seed=61, crag_scale=1.05,
        )
    else:
        img = render_mountain_range(
            img, ridge,
            snow_lit=hex_rgb("#a8c0dd"), snow_shd=hex_rgb("#405a80"),
            rock_lit=hex_rgb("#354b6e"), rock_shd=hex_rgb("#132037"),
            mist_col=hex_rgb("#1b2e4d"), mist_bottom=0.52, mist_top=0.06,
            seed=61, crag_scale=1.05,
        )

    glow = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img, "RGBA")
    glow_draw = ImageDraw.Draw(glow, "RGBA") if dark else None

    mid_col = hex_rgb("#dce6f0") if not dark else hex_rgb("#2a3d5a")
    draw.polygon([(0, h), (0, 745), (380, 690), (800, 760), (800, h)], fill=mid_col + (255,))
    draw_landwasser_viaduct(draw, glow_draw, w, x_start=120, span_w=540, deck_y=695, floor_y=920, dark=dark)
    draw.polygon([(0, h), (0, 860), (420, 800), (800, 875), (800, h)], fill=(hex_rgb("#1e3633") if not dark else hex_rgb("#0b1820")) + (255,))

    spruce_cols = (
        (hex_rgb("#172e2b"), hex_rgb("#21403b"), hex_rgb("#2e554d"), hex_rgb("#dce8f0"), hex_rgb("#2d221c"))
        if not dark else
        (hex_rgb("#081218"), hex_rgb("#0f1f27"), hex_rgb("#193039"), hex_rgb("#48607b"), hex_rgb("#120f10"))
    )
    rng = random.Random(321)
    for k, tx in enumerate(np.linspace(20, 780, 18)):
        ty = rng.uniform(960, 1185)
        th = rng.uniform(180, 310)
        draw_spruce_tree(draw, w, float(tx), ty, th, th * 0.42, spruce_cols, dark=dark, snow_cap=True, seed=2000 + k)
    draw_swiss_chalet(draw, glow_draw, w, 590, 855, scale=1.1, dark=dark)

    if dark:
        img.alpha_composite(glow.filter(ImageFilter.GaussianBlur(radius=9.0)))

    out = img.convert("RGB").filter(ImageFilter.GaussianBlur(radius=0.3))
    fname = "alpine-mobile-dark.webp" if dark else "alpine-mobile-light.webp"
    path = os.path.join(OUT_DIR, fname)
    out.save(path, "WEBP", quality=72, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


# ---------------------------------------------------------------------------
# Localized Swiss Railway Tickets (560x300 RGB, pure #ffffff bg for multiply)
# ---------------------------------------------------------------------------

def generate_ticket(lang="pl"):
    w, h = 560, 300
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    ink = hex_rgb("#2b2522")
    ink_soft = hex_rgb("#5e534c")
    swiss_red = hex_rgb("#a82c28")

    d.rectangle([14, 14, w - 14, h - 14], outline=ink, width=4)
    d.rectangle([22, 22, w - 22, h - 22], outline=ink_soft, width=2)

    stub_x = 408
    for yy in range(28, h - 28, 14):
        d.line([(stub_x, yy), (stub_x, min(yy + 8, h - 28))], fill=ink_soft, width=2)

    d.rectangle([30, 32, stub_x - 16, 78], fill=swiss_red)
    cx, cy = 58, 55
    d.rectangle([cx - 12, cy - 4, cx + 12, cy + 4], fill=(255, 255, 255))
    d.rectangle([cx - 4, cy - 12, cx + 4, cy + 12], fill=(255, 255, 255))

    f_head = load_font(23, bold=True)
    f_sub = load_font(16, bold=True, mono=True)
    f_route = load_font(25, bold=True)
    f_info = load_font(17, bold=True, mono=True)
    f_small = load_font(14, bold=True, mono=True)
    f_stamp = load_font(15, bold=True)

    if lang == "pl":
        head_txt = "KOLEJ ALPEJSKA"
        cls_txt = "BILET · 2 KLASA"
        route_txt = "CHUR → ST. MORITZ"
        seat_txt = "WAGON 4 · MIEJSCE 22"
        date_txt = "WAŻNY: 21.12.2026"
        stub_top = "2 KL"
        stub_mid = "21.12"
        stub_bot = "NR 0482"
        stamp_txt = "KONTROLA"
    else:
        head_txt = "ALPINE RAIL"
        cls_txt = "TICKET · CLASS 2"
        route_txt = "CHUR → ST. MORITZ"
        seat_txt = "COACH 4 · SEAT 22"
        date_txt = "VALID: 21.12.2026"
        stub_top = "CL 2"
        stub_mid = "21.12"
        stub_bot = "NO 0482"
        stamp_txt = "CHECKED"

    d.text((84, 42), head_txt, fill=(255, 255, 255), font=f_head)
    d.text((38, 94), cls_txt, fill=swiss_red, font=f_sub)
    d.text((38, 128), route_txt, fill=ink, font=f_route)

    d.line([(38, 174), (stub_x - 22, 174)], fill=ink_soft, width=2)
    d.text((38, 192), seat_txt, fill=ink, font=f_info)
    d.text((38, 224), date_txt, fill=ink_soft, font=f_small)

    stamp = Image.new("RGBA", (146, 48), (0, 0, 0, 0))
    sd = ImageDraw.Draw(stamp)
    sd.rounded_rectangle([4, 4, 142, 44], radius=6, outline=swiss_red + (185,), width=3)
    sb = sd.textbbox((0, 0), stamp_txt, font=f_stamp)
    tw_s, th_s = sb[2] - sb[0], sb[3] - sb[1]
    sd.text(((146 - tw_s) * 0.5, (48 - th_s) * 0.5 - 2), stamp_txt, fill=swiss_red + (185,), font=f_stamp)
    stamp_rot = stamp.rotate(9, expand=True, resample=Image.Resampling.BICUBIC)
    img.paste(stamp_rot, (248, 206), stamp_rot)

    d.text((stub_x + 28, 44), stub_top, fill=swiss_red, font=load_font(26, bold=True))
    d.text((stub_x + 24, 96), stub_mid, fill=ink, font=load_font(24, bold=True, mono=True))
    d.text((stub_x + 36, 140), "CHUR", fill=ink_soft, font=f_small)
    d.text((stub_x + 56, 162), "→", fill=swiss_red, font=load_font(20, bold=True))
    d.text((stub_x + 34, 190), "ST.M.", fill=ink_soft, font=f_small)
    d.text((stub_x + 26, 236), stub_bot, fill=ink_soft, font=load_font(14, bold=True, mono=True))

    path = os.path.join(OUT_DIR, f"ticket-{lang}.webp")
    img.save(path, "WEBP", quality=88, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


def horiz_motion_blur_rgba(img, radius=14):
    """Wrap-aware horizontal directional motion blur simulating ~90 km/h train speed."""
    arr = np.asarray(img, dtype=np.float32)
    k = max(3, int(radius) | 1)
    # Use soft cosine-weighted horizontal kernel so silhouettes streak smoothly without box banding
    t = np.linspace(-1.0, 1.0, k, dtype=np.float32)
    ker = 0.25 + 0.75 * np.clip(np.cos(t * math.pi * 0.5), 0.0, 1.0) ** 1.3
    ker /= ker.sum()
    # Premultiply RGB by alpha before blurring so dark edges don't bleed black halos
    alpha = arr[:, :, 3:4] / 255.0
    rgb_pre = arr[:, :, :3] * alpha
    half = k // 2
    out_pre = np.zeros_like(rgb_pre)
    out_a = np.zeros_like(alpha)
    for i, w_k in enumerate(ker):
        shift = i - half
        out_pre += np.roll(rgb_pre, shift, axis=1) * w_k
        out_a += np.roll(alpha, shift, axis=1) * w_k
    safe_a = np.maximum(out_a, 1e-4)
    out_rgb = np.where(out_a > 1e-4, out_pre / safe_a, 0.0)
    out = np.concatenate([np.clip(out_rgb, 0, 255), np.clip(out_a * 255.0, 0, 255)], axis=2)
    return Image.fromarray(out.astype(np.uint8), "RGBA")


def generate_near_strip(dark=False):
    """
    Fast foreground trackside strip (2400x640 RGBA, seamless X):
    - Overhead electric catenary masts (słupy trakcyjne) with cross-arms, insulators & sagging wire
    - Low trackside wooden fence posts & snow embankment bushes
    - Motion-blurred horizontally to convey authentic ~90 km/h train velocity!
    """
    w, h = 2400, 640
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img, "RGBA")

    pole_col = hex_rgb("#394048") if not dark else hex_rgb("#161d28")
    pole_hi = hex_rgb("#6c7682") if not dark else hex_rgb("#334154")
    wire_col = hex_rgb("#262b30") if not dark else hex_rgb("#0c111a")
    bush_dark = hex_rgb("#162924") if not dark else hex_rgb("#071014")
    bush_mid = hex_rgb("#233f36") if not dark else hex_rgb("#0d1c22")
    snow_rim = hex_rgb("#e4edf4") if not dark else hex_rgb("#4d6480")
    fence_col = hex_rgb("#4d3c2f") if not dark else hex_rgb("#1c1718")

    # 1. Overhead sagging catenary & contact wires (three periodic spans per 2400 px strip -> pole every 800 px)
    # Vertical coordinates matched to 3D perspective planeNear (x=4.2m, z in [-6.0, +5.6])
    pole_xs = [340, 1140, 1940]
    span = 800
    wire_y_contact = 152
    wire_y_mess_top = 102
    # Lower contact wire (nearly straight, very subtle bounce)
    d.line([(0, wire_y_contact), (w, wire_y_contact)], fill=wire_col + (225,), width=3)
    # Upper messenger wire (parabolic sag between masts) + vertical dropper wires
    prev_pt = None
    for x in range(0, w + 1, 10):
        # Distance inside span between poles
        local = ((x - pole_xs[0]) % span) / span
        sag = 4.0 * local * (1.0 - local) * 26.0
        wy = wire_y_mess_top + sag
        if prev_pt is not None:
            d.line([prev_pt, (x, wy)], fill=wire_col + (195,), width=2)
        if x % 100 == 0 and abs(local - 0.5) < 0.42:
            d.line([(x, wy), (x, wire_y_contact)], fill=wire_col + (135,), width=1)
        prev_pt = (x, wy)

    # 2. Trackside electric catenary masts (H-beam steel silhouette + cantilever bracket + insulators)
    for px in pole_xs:
        def _mast(dx):
            mx = px + dx
            # Tall steel mast rising past top of window frame down to trackbed
            d.rectangle([mx - 12, -10, mx + 12, h], fill=pole_col + (255,))
            d.rectangle([mx - 12, -10, mx - 5, h], fill=pole_hi + (255,))
            # Cross-diagonal steel flange notches subtly suggesting lattice mast
            for yy in range(20, h, 38):
                d.line([(mx - 10, yy), (mx + 10, yy + 20)], fill=pole_hi + (135,), width=2)
                d.line([(mx + 10, yy), (mx - 10, yy + 20)], fill=wire_col + (135,), width=2)
            # Cantilever arm extending over the rail line
            arm_dir = 1
            d.line([(mx, 96), (mx + arm_dir * 124, wire_y_mess_top)], fill=pole_col + (255,), width=5)
            d.line([(mx, 174), (mx + arm_dir * 116, wire_y_contact - 4)], fill=pole_col + (255,), width=4)
            # Small ceramic ribbed insulators near mast
            for ix in (mx + 22, mx + 34, mx + 46):
                d.rectangle([ix - 3, 92, ix + 3, 106], fill=snow_rim + (240,))
            # Subtle mileage number plaque lower down on mast
            d.rectangle([mx - 14, 310, mx + 14, 338], fill=hex_rgb("#edeae2" if not dark else "#495668") + (245,))
        wrap_draw(w, _mast)

    # 3. Low rhythmic wooden railway snow-fence posts rushing past near trackbed
    rng = random.Random(909)
    for i in range(22):
        fx = (i / 22.0) * w + rng.uniform(-16, 16)
        fy_top = rng.uniform(355, 378)
        wrap_draw(w, lambda dx: d.rectangle([fx + dx - 5, fy_top, fx + dx + 5, h], fill=fence_col + (235,)))
    # Horizontal rail wire/plank
    d.line([(0, 386), (w, 386)], fill=fence_col + (195,), width=4)

    # 4. Near trackside dark pine tips & snowy bushes skimming smoothly to bottom edge
    for i in range(32):
        bx = (i / 32.0) * w + rng.uniform(-24, 24)
        bw = rng.uniform(95, 190)
        bh = rng.uniform(165, 275)
        def _bush(dx):
            cx = bx + dx
            pts = [
                (cx - bw * 0.56, h),
                (cx - bw * 0.36, h - bh * 0.62),
                (cx - bw * 0.08, h - bh),
                (cx + bw * 0.24, h - bh * 0.72),
                (cx + bw * 0.52, h),
            ]
            d.polygon(pts, fill=bush_dark + (255,))
            d.polygon(pts[:4], fill=bush_mid + (165,))
            # Snow frosting along upper slope
            spts = [
                (cx - bw * 0.38, h - bh * 0.56),
                (cx - bw * 0.08, h - bh),
                (cx + bw * 0.16, h - bh * 0.76),
                (cx - bw * 0.06, h - bh * 0.68),
            ]
            d.polygon(spts, fill=snow_rim + (195 if not dark else 110,))
        wrap_draw(w, _bush)

    # Soft directional horizontal motion blur (strong enough to scream "moving train" while keeping mast recognizable!)
    blurred = horiz_motion_blur_rgba(img, radius=11)
    fname = "alpine-near-dark.webp" if dark else "alpine-near-light.webp"
    path = os.path.join(OUT_DIR, fname)
    blurred.save(path, "WEBP", quality=78, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


def generate_condensation_patch():
    """
    Generate non-uniform organic winter condensation mask (1024x768 RGB grayscale):
      - WHITE (225-255) = dense frosted condensation (blur + milky veil)
      - BLACK (0-35)    = crystal-clear glass showing crisp Alps & catenary poles!
    Leaves upper & outer glass mostly open while concentrating a rich organic
    multi-lobe breath patch right over the smaller play zone!
    """
    w, h = 1024, 768
    xs = np.linspace(0.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]

    # Multi-scale organic noise warping edge contours & breaking up uniformity
    n1 = periodic_2d_noise(h, w, seed=401, fx=8, fy=6)
    n2 = periodic_2d_noise(h, w, seed=402, fx=18, fy=14)
    n3 = periodic_2d_noise(h, w, seed=403, fx=42, fy=32)
    fbm = (n1 * 0.52 + n2 * 0.32 + n3 * 0.16)

    # 1. Narrow realistic cold-gasket edge frost along far-left seal & bottom sill (leaves scenic left window crystal clear!)
    corner_frost = np.clip((0.07 - xs + (fbm - 0.5) * 0.06) / 0.06, 0.0, 1.0) * 0.68
    sill_frost = np.clip((ys - 0.86 + (fbm - 0.5) * 0.09) / 0.14, 0.0, 1.0) * 0.64

    # 2. Localized organic multi-lobe breath patch right over the closer play zone (wx in [0.27, 0.85], wy in [0.06, 0.88])
    def lobe(cx, cy, rx, ry, amp=1.0):
        d2 = ((xs - cx) / rx) ** 2 + ((ys - cy) / ry) ** 2
        return amp * np.exp(-d2 * 1.45)

    # Smooth probabilistic union (zero ridge seams between overlapping lobes!)
    lobes = [
        lobe(0.56, 0.48, 0.26, 0.30, 0.98),
        lobe(0.40, 0.47, 0.16, 0.21, 0.92),
        lobe(0.72, 0.44, 0.18, 0.29, 0.94),
        lobe(0.62, 0.70, 0.21, 0.20, 0.90),
        lobe(0.64, 0.24, 0.19, 0.20, 0.88),
    ]
    inv = np.ones_like(lobes[0])
    for lb in lobes:
        inv *= (1.0 - np.clip(lb, 0.0, 0.99))
    patch = 1.0 - inv
    # Warp edges irregularly with fBm so patch reads like human breath condensation, NOT an oval!
    # Keep interior rich & dense (0.94..1.00) so pure mask-only wipes pop crisply with ZERO stroke outlines!
    patch_warped = np.clip((patch + (fbm - 0.5) * 0.42 - 0.28) / 0.34, 0.0, 1.0)
    patch_tex = np.where(patch_warped > 0.75, 0.94 + 0.06 * n3, patch_warped * (0.90 + 0.10 * n3))

    # Combine narrow gasket frost + bottom sill + dense near breath patch
    fog = np.clip(np.maximum.reduce([corner_frost, sill_frost, patch_tex]), 0.0, 1.0)
    # Keep clear glass genuinely clear (~0) outside frosted areas
    fog = np.where(fog < 0.06, 0.0, fog)
    fog_u8 = np.clip(fog * 255.0, 0, 255).astype(np.uint8)
    out = Image.fromarray(fog_u8, "L").filter(ImageFilter.GaussianBlur(radius=2.0)).convert("RGB")

    path = os.path.join(OUT_DIR, "condensation-patch.webp")
    out.save(path, "WEBP", quality=82, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


def generate_breath_cloud(idx=1):
    """
    Generate organic turbulent fBm vapor cloud sprite (640x640 RGBA)
    for realistic multi-stage breath-fogging + inward edge evaporation!
    """
    w = h = 640
    seed = 710 if idx == 1 else 720
    xs = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    ys = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]

    n1 = periodic_2d_noise(h, w, seed=seed, fx=6, fy=6)
    n2 = periodic_2d_noise(h, w, seed=seed + 1, fx=14, fy=14)
    n3 = periodic_2d_noise(h, w, seed=seed + 2, fx=30, fy=30)
    fbm = n1 * 0.55 + n2 * 0.30 + n3 * 0.15

    if idx == 1:
        blobs = (
            np.exp(-(((xs + 0.08) / 0.52) ** 2 + ((ys - 0.02) / 0.44) ** 2) * 1.9)
            + 0.72 * np.exp(-(((xs - 0.24) / 0.38) ** 2 + ((ys + 0.12) / 0.34) ** 2) * 2.1)
            + 0.65 * np.exp(-(((xs + 0.28) / 0.32) ** 2 + ((ys - 0.18) / 0.32) ** 2) * 2.2)
        )
    else:
        blobs = (
            np.exp(-(((xs - 0.06) / 0.50) ** 2 + ((ys + 0.06) / 0.46) ** 2) * 1.8)
            + 0.70 * np.exp(-(((xs + 0.22) / 0.36) ** 2 + ((ys + 0.16) / 0.36) ** 2) * 2.0)
            + 0.62 * np.exp(-(((xs - 0.26) / 0.32) ** 2 + ((ys - 0.22) / 0.30) ** 2) * 2.2)
        )

    density = np.clip((blobs * 0.62 + (fbm - 0.42) * 0.92 - 0.22) / 0.68, 0.0, 1.0)
    # Taper strictly to 0 before image borders so no hard square box edges ever appear
    border_r = np.maximum(np.abs(xs), np.abs(ys))
    edge_fade = np.clip((0.94 - border_r) / 0.24, 0.0, 1.0)
    alpha = np.clip(density * edge_fade, 0.0, 1.0)
    alpha_u8 = (alpha ** 1.15 * 242.0).astype(np.uint8)

    # Pure airy mist color (slightly cool translucent white)
    rgba = np.zeros((h, w, 4), dtype=np.uint8)
    shade = np.clip(236.0 + 18.0 * fbm, 0, 255).astype(np.uint8)
    rgba[:, :, 0] = shade
    rgba[:, :, 1] = np.clip(shade.astype(np.int32) + 4, 0, 255).astype(np.uint8)
    rgba[:, :, 2] = np.clip(shade.astype(np.int32) + 10, 0, 255).astype(np.uint8)
    rgba[:, :, 3] = alpha_u8

    img = Image.fromarray(rgba, "RGBA").filter(ImageFilter.GaussianBlur(radius=3.5))
    path = os.path.join(OUT_DIR, f"breath-cloud-{idx}.webp")
    img.save(path, "WEBP", quality=82, method=6)
    print(f"Saved {path} ({os.path.getsize(path)//1024} KB)")


def main():
    generate_far_strip(dark=False)
    generate_far_strip(dark=True)
    generate_mid_strip(dark=False)
    generate_mid_strip(dark=True)
    generate_near_strip(dark=False)
    generate_near_strip(dark=True)
    generate_condensation_patch()
    generate_breath_cloud(1)
    generate_breath_cloud(2)
    generate_mobile_vista(dark=False)
    generate_mobile_vista(dark=True)
    generate_ticket("pl")
    generate_ticket("en")
    print("Alpine textures v3 complete.")


if __name__ == "__main__":
    main()

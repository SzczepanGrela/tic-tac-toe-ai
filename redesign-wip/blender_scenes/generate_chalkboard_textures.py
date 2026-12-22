"""
Generate high-resolution real-world textures & localized PL/EN multiply overlays
for Scene #3 v3: chalkboard-class (Polish school).

Outputs:
  ./textures_chalkboard/
    - earth_globe_map.png     (2048x1024, Natural Earth 110m countries, equirectangular)
    - polish_clock_dial.png   (1024x1024, clean quartz wall clock dial, UTC label, NO hands)
  ../ttt-redesign-preview/assets/scenes/chalkboard/
    - notice-plan-pl.webp     (640x460, pure #ffffff bg for mix-blend-mode: multiply)
    - notice-plan-en.webp     (640x460)
    - notice-wzory-pl.webp    (520x640)
    - notice-wzory-en.webp    (520x640)
    - notice-dyzurni-pl.webp  (360x360)
    - notice-dyzurni-en.webp  (360x360)
    - chalk-box-pl.webp       (512x256)
    - chalk-box-en.webp       (512x256)

Run with system python3 (requires Pillow + numpy).
"""

import json
import math
import os
import subprocess
import urllib.request

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
TEX_DIR = os.path.join(SCRIPT_DIR, "textures_chalkboard")
OUT_DIR = os.path.abspath(
    os.path.join(SCRIPT_DIR, "..", "ttt-redesign-preview", "assets", "scenes", "chalkboard")
)
os.makedirs(TEX_DIR, exist_ok=True)
os.makedirs(OUT_DIR, exist_ok=True)

NE_URL = (
    "https://raw.githubusercontent.com/nvkelso/natural-earth-vector/"
    "master/geojson/ne_110m_admin_0_countries.geojson"
)
NE_CACHE = os.path.join(TEX_DIR, "ne_110m_admin_0_countries.geojson")


def find_font(family, bold=False, fallback_paths=()):
    style = f"{family}:bold" if bold else family
    try:
        out = subprocess.check_output(
            ["fc-match", "-f", "%{file}", style], stderr=subprocess.DEVNULL, text=True
        ).strip()
        if out and os.path.isfile(out):
            return out
    except Exception:
        pass
    for p in fallback_paths:
        if os.path.isfile(p):
            return p
    return None


FONT_BOLD_PATH = find_font(
    "Liberation Sans",
    bold=True,
    fallback_paths=(
        "/usr/share/fonts/liberation/LiberationSans-Bold.ttf",
        "/usr/share/fonts/TTF/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    ),
)
FONT_REG_PATH = find_font(
    "Liberation Sans",
    bold=False,
    fallback_paths=(
        "/usr/share/fonts/liberation/LiberationSans-Regular.ttf",
        "/usr/share/fonts/TTF/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    ),
)


def load_font(path, size):
    if path and os.path.isfile(path):
        return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def ensure_ne_geojson():
    if not os.path.isfile(NE_CACHE) or os.path.getsize(NE_CACHE) < 10000:
        print(f"Downloading Natural Earth 110m countries to {NE_CACHE}...")
        urllib.request.urlretrieve(NE_URL, NE_CACHE)
    with open(NE_CACHE, "r", encoding="utf-8") as f:
        return json.load(f)


def generate_earth_globe_map():
    w, h = 2048, 1024
    data = ensure_ne_geojson()

    lat_rad = np.linspace(math.pi * 0.5, -math.pi * 0.5, h, dtype=np.float32)[:, None]
    eq_fac = np.clip(np.cos(lat_rad), 0.0, 1.0) ** 0.75
    ocean_pole = np.array([98.0, 146.0, 178.0], dtype=np.float32)
    ocean_eq = np.array([130.0, 180.0, 206.0], dtype=np.float32)
    ocean_rgb = ocean_pole * (1.0 - eq_fac[:, :, None]) + ocean_eq * eq_fac[:, :, None]

    lon_x = np.linspace(0.0, 2.0 * math.pi, w, dtype=np.float32)[None, :]
    grain = 2.2 * np.sin(lon_x * 9.0 + lat_rad * 7.0) + 1.6 * np.cos(lon_x * 23.0 - lat_rad * 19.0)
    ocean_rgb = np.clip(ocean_rgb + grain[:, :, None], 0, 255).astype(np.uint8)
    base_img = Image.fromarray(ocean_rgb, mode="RGB")

    def to_xy(lon, lat):
        return ((lon + 180.0) / 360.0 * w, (90.0 - lat) / 180.0 * h)

    land_mask = Image.new("L", (w, h), 0)
    lm_draw = ImageDraw.Draw(land_mask)
    for feat in data["features"]:
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polys = [coords] if gtype == "Polygon" else (coords if gtype == "MultiPolygon" else [])
        for poly in polys:
            if not poly:
                continue
            outer = [to_xy(pt[0], pt[1]) for pt in poly[0]]
            if len(outer) >= 3:
                lm_draw.polygon(outer, fill=255)
            for hole in poly[1:]:
                hpts = [to_xy(pt[0], pt[1]) for pt in hole]
                if len(hpts) >= 3:
                    lm_draw.polygon(hpts, fill=0)

    shelf_blur = np.array(land_mask.filter(ImageFilter.GaussianBlur(radius=10)), dtype=np.float32) / 255.0
    shelf_blur = np.clip(shelf_blur * 1.45, 0.0, 1.0)
    land_arr = np.array(land_mask, dtype=np.float32) / 255.0
    halo_fac = np.clip(shelf_blur * (1.0 - land_arr), 0.0, 1.0) * 0.42
    shelf_col = np.array([186.0, 224.0, 232.0], dtype=np.float32)
    ocean_f = np.array(base_img, dtype=np.float32)
    ocean_f = ocean_f * (1.0 - halo_fac[:, :, None]) + shelf_col * halo_fac[:, :, None]
    base_img = Image.fromarray(np.clip(ocean_f, 0, 255).astype(np.uint8), mode="RGB")

    grat_layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grat_layer)
    for lon in range(-180, 181, 15):
        x = (lon + 180.0) / 360.0 * w
        gd.line([(x, 0), (x, h)], fill=(44, 72, 92, 62 if lon % 30 == 0 else 42), width=1)
    for lat in range(-75, 76, 15):
        y = (90.0 - lat) / 180.0 * h
        if lat == 0:
            gd.line([(0, y), (w, y)], fill=(110, 62, 52, 118), width=2)
        else:
            gd.line([(0, y), (w, y)], fill=(44, 72, 92, 62 if lat % 30 == 0 else 42), width=1)
    for special_lat, col in (
        (23.437, (118, 72, 56, 86)),
        (-23.437, (118, 72, 56, 86)),
        (66.563, (56, 80, 102, 74)),
        (-66.563, (56, 80, 102, 74)),
    ):
        y = (90.0 - special_lat) / 180.0 * h
        for x0 in range(0, w, 18):
            gd.line([(x0, y), (min(w, x0 + 9), y)], fill=col, width=1)

    base_img = Image.alpha_composite(base_img.convert("RGBA"), grat_layer).convert("RGB")

    palette = [
        hex_rgb("#a8c28c"),
        hex_rgb("#dcc88e"),
        hex_rgb("#d6a88c"),
        hex_rgb("#c9b57f"),
        hex_rgb("#c6b2b6"),
        hex_rgb("#9ec0a7"),
        hex_rgb("#d2be96"),
    ]
    poland_color = hex_rgb("#cf7c6a")
    antarctica_color = hex_rgb("#e4e6e0")
    greenland_color = hex_rgb("#dce0d5")
    border_col = hex_rgb("#494138")

    cw, ch = w * 2, h * 2
    countries_img = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    cd = ImageDraw.Draw(countries_img)

    def to_cxy(lon, lat):
        return ((lon + 180.0) / 360.0 * cw, (90.0 - lat) / 180.0 * ch)

    for idx, feat in enumerate(data["features"]):
        props = feat.get("properties") or {}
        admin = str(props.get("ADMIN") or props.get("NAME") or "")
        mc = props.get("MAPCOLOR7")
        try:
            mc_idx = (int(mc) - 1) % len(palette)
        except Exception:
            mc_idx = idx % len(palette)

        if admin == "Poland":
            fill = poland_color
        elif admin == "Antarctica":
            fill = antarctica_color
        elif admin == "Greenland":
            fill = greenland_color
        else:
            base_c = palette[mc_idx]
            jitter = ((idx * 37) % 15) - 7
            fill = tuple(max(0, min(255, c + jitter)) for c in base_c)

        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polys = [coords] if gtype == "Polygon" else (coords if gtype == "MultiPolygon" else [])
        for poly in polys:
            if not poly:
                continue
            outer = [to_cxy(pt[0], pt[1]) for pt in poly[0]]
            if len(outer) >= 3:
                cd.polygon(outer, fill=fill + (255,))
            for hole in poly[1:]:
                hpts = [to_cxy(pt[0], pt[1]) for pt in hole]
                if len(hpts) >= 3:
                    cd.polygon(hpts, fill=(0, 0, 0, 0))

    for feat in data["features"]:
        geom = feat.get("geometry") or {}
        gtype = geom.get("type")
        coords = geom.get("coordinates") or []
        polys = [coords] if gtype == "Polygon" else (coords if gtype == "MultiPolygon" else [])
        for poly in polys:
            if not poly:
                continue
            outer = [to_cxy(pt[0], pt[1]) for pt in poly[0]]
            if len(outer) >= 3:
                cd.line(outer + [outer[0]], fill=border_col + (225,), width=2, joint="curve")
            for hole in poly[1:]:
                hpts = [to_cxy(pt[0], pt[1]) for pt in hole]
                if len(hpts) >= 3:
                    cd.line(hpts + [hpts[0]], fill=border_col + (200,), width=2, joint="curve")

    countries_ds = countries_img.resize((w, h), Image.Resampling.LANCZOS)
    out = Image.alpha_composite(base_img.convert("RGBA"), countries_ds)

    grat_land = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gld = ImageDraw.Draw(grat_land)
    for lon in range(-180, 181, 30):
        x = (lon + 180.0) / 360.0 * w
        gld.line([(x, 0), (x, h)], fill=(45, 42, 36, 26), width=1)
    for lat in range(-60, 61, 30):
        y = (90.0 - lat) / 180.0 * h
        if lat == 0:
            gld.line([(0, y), (w, y)], fill=(120, 56, 46, 58), width=1)
        else:
            gld.line([(0, y), (w, y)], fill=(45, 42, 36, 26), width=1)
    out = Image.alpha_composite(out, grat_land).convert("RGB")

    rng = np.random.default_rng(42)
    arr = np.array(out, dtype=np.float32) + rng.normal(0.0, 1.8, (h, w, 3))
    out = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")

    path = os.path.join(TEX_DIR, "earth_globe_map.png")
    out.save(path, format="PNG")
    print(f"Saved {path} ({out.size})")


def generate_polish_clock_dial():
    s = 1024
    cx = cy = s // 2

    yy, xx = np.mgrid[0:s, 0:s].astype(np.float32)
    rr = np.hypot(xx - cx, yy - cy) / (s * 0.5)
    base_col = np.array([244.0, 240.0, 230.0], dtype=np.float32)
    edge_col = np.array([218.0, 212.0, 199.0], dtype=np.float32)
    t = np.clip((rr - 0.68) / 0.34, 0.0, 1.0) ** 1.6
    arr = base_col * (1.0 - t[:, :, None]) + edge_col * t[:, :, None]
    img = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB")
    draw = ImageDraw.Draw(img)

    ink = hex_rgb("#1c2024")
    muted = hex_rgb("#525c64")

    r_outer = int(s * 0.445)
    draw.ellipse((cx - r_outer, cy - r_outer, cx + r_outer, cy + r_outer), outline=hex_rgb("#b9b2a4"), width=3)

    for i in range(60):
        ang = math.radians(i * 6.0 - 90.0)
        ca, sa = math.cos(ang), math.sin(ang)
        is_hr = (i % 5 == 0)
        r0 = s * (0.392 if is_hr else 0.415)
        r1 = s * 0.436
        draw.line(
            [(cx + ca * r0, cy + sa * r0), (cx + ca * r1, cy + sa * r1)],
            fill=ink if is_hr else hex_rgb("#484d52"),
            width=11 if is_hr else 4,
        )

    num_font = load_font(FONT_BOLD_PATH, 92)
    r_num = s * 0.312
    for hr in range(1, 13):
        ang = math.radians(hr * 30.0 - 90.0)
        tx = cx + math.cos(ang) * r_num
        ty = cy + math.sin(ang) * r_num
        txt = str(hr)
        bbox = draw.textbbox((0, 0), txt, font=num_font)
        tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
        draw.text((tx - tw * 0.5 - bbox[0], ty - th * 0.5 - bbox[1]), txt, fill=ink, font=num_font)

    utc_font = load_font(FONT_BOLD_PATH, 34)
    utext = "UTC"
    ub = draw.textbbox((0, 0), utext, font=utc_font)
    draw.text(
        (cx - (ub[2] - ub[0]) * 0.5 - ub[0], cy - s * 0.145 - (ub[3] - ub[1]) * 0.5 - ub[1]),
        utext,
        fill=muted,
        font=utc_font,
    )
    sub_font = load_font(FONT_REG_PATH, 22)
    stext = "PL • 24H"
    sb = draw.textbbox((0, 0), stext, font=sub_font)
    draw.text(
        (cx - (sb[2] - sb[0]) * 0.5 - sb[0], cy + s * 0.165 - (sb[3] - sb[1]) * 0.5 - sb[1]),
        stext,
        fill=hex_rgb("#888e92"),
        font=sub_font,
    )

    path = os.path.join(TEX_DIR, "polish_clock_dial.png")
    img.save(path, format="PNG")
    print(f"Saved {path} ({img.size})")


def generate_notice_plan(lang):
    """Pure #ffffff background artwork for mix-blend-mode: multiply over blank 3D paper."""
    w, h = 640, 460
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    if lang == "pl":
        title = "PLAN LEKCJI"
        days = ["Pon", "Wt", "Śr", "Cz", "Pt"]
        lessons = [
            ["Mat.", "Pol.", "Ang.", "Hist.", "Mat."],
            ["Pol.", "Mat.", "Biol.", "Ang.", "Pol."],
            ["Ang.", "Fiz.", "Pol.", "Mat.", "Inf."],
            ["Geog.", "Hist.", "Mat.", "Chem.", "W-F"],
            ["Fiz.", "W-F", "Plast.", "Pol.", "Muz."],
            ["W-F", "Inf.", "Ang.", "Geog.", "Godz."],
        ]
    else:
        title = "TIMETABLE"
        days = ["Mon", "Tue", "Wed", "Thu", "Fri"]
        lessons = [
            ["Math", "Eng.", "Hist.", "Sci.", "Math"],
            ["Eng.", "Math", "Biol.", "Eng.", "Art"],
            ["Sci.", "Phys.", "Eng.", "Math", "CS"],
            ["Geog.", "Hist.", "Math", "Chem.", "P.E."],
            ["Phys.", "P.E.", "Art", "Eng.", "Music"],
            ["P.E.", "CS", "Hist.", "Geog.", "Study"],
        ]

    # Header pushed down slightly (y=40) to stay cleanly clear of top-corner 3D push-pins
    d.rectangle((30, 40, w - 30, 96), fill=hex_rgb("#265279"))
    f_title = load_font(FONT_BOLD_PATH, 31)
    tb = d.textbbox((0, 0), title, font=f_title)
    d.text(
        ((w - (tb[2] - tb[0])) * 0.5 - tb[0], 68 - (tb[3] - tb[1]) * 0.5 - tb[1]),
        title,
        fill=(255, 255, 255),
        font=f_title,
    )

    tints = [
        hex_rgb("#ebf1f7"),
        hex_rgb("#f7f1e6"),
        hex_rgb("#edf5eb"),
        hex_rgb("#f8ede8"),
        hex_rgb("#f2edf7"),
        hex_rgb("#ecf3f5"),
    ]
    x0, y0 = 30, 110
    nr_w = 42
    col_w = (w - 60 - nr_w) / 5.0
    hdr_h = 36
    row_h = 46

    f_hdr = load_font(FONT_BOLD_PATH, 21)
    f_cell = load_font(FONT_BOLD_PATH, 19)
    grid_col = hex_rgb("#68747f")
    ink = hex_rgb("#1c242b")

    d.rectangle((x0, y0, x0 + nr_w, y0 + hdr_h), fill=hex_rgb("#d6e2ec"), outline=grid_col, width=2)
    for ci, day in enumerate(days):
        cx0 = x0 + nr_w + ci * col_w
        d.rectangle((cx0, y0, cx0 + col_w, y0 + hdr_h), fill=hex_rgb("#d6e2ec"), outline=grid_col, width=2)
        db = d.textbbox((0, 0), day, font=f_hdr)
        d.text(
            (cx0 + (col_w - (db[2] - db[0])) * 0.5 - db[0], y0 + hdr_h * 0.5 - (db[3] - db[1]) * 0.5 - db[1]),
            day,
            fill=ink,
            font=f_hdr,
        )

    for ri, row in enumerate(lessons):
        ry0 = y0 + hdr_h + ri * row_h
        d.rectangle((x0, ry0, x0 + nr_w, ry0 + row_h), fill=hex_rgb("#ece9e0"), outline=grid_col, width=2)
        nb = d.textbbox((0, 0), str(ri + 1), font=f_hdr)
        d.text(
            (x0 + (nr_w - (nb[2] - nb[0])) * 0.5 - nb[0], ry0 + row_h * 0.5 - (nb[3] - nb[1]) * 0.5 - nb[1]),
            str(ri + 1),
            fill=ink,
            font=f_hdr,
        )
        for ci, subj in enumerate(row):
            cx0 = x0 + nr_w + ci * col_w
            d.rectangle((cx0, ry0, cx0 + col_w, ry0 + row_h), fill=tints[(ri + ci) % len(tints)], outline=grid_col, width=1)
            sb = d.textbbox((0, 0), subj, font=f_cell)
            d.text(
                (cx0 + (col_w - (sb[2] - sb[0])) * 0.5 - sb[0], ry0 + row_h * 0.5 - (sb[3] - sb[1]) * 0.5 - sb[1]),
                subj,
                fill=ink,
                font=f_cell,
            )

    path = os.path.join(OUT_DIR, f"notice-plan-{lang}.webp")
    img.save(path, format="WEBP", quality=92)
    print(f"Saved {path} ({img.size})")


def generate_notice_wzory(lang):
    w, h = 520, 640
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    # Subtle graph paper grid
    for gx in range(24, w, 24):
        d.line([(gx, 38), (gx, h - 20)], fill=hex_rgb("#e9e9e6"), width=1)
    for gy in range(44, h - 18, 24):
        d.line([(20, gy), (w - 20, gy)], fill=hex_rgb("#e9e9e6"), width=1)

    title = "WZORY" if lang == "pl" else "FORMULAS"
    area_eq = "P = π · r²" if lang == "pl" else "A = π · r²"
    circ_eq = "L = 2 · π · r" if lang == "pl" else "C = 2 · π · r"

    # Header cleared below top-center 3D push-pin
    d.rectangle((26, 40, w - 26, 96), fill=hex_rgb("#2a6247"))
    f_title = load_font(FONT_BOLD_PATH, 30)
    tb = d.textbbox((0, 0), title, font=f_title)
    d.text(
        ((w - (tb[2] - tb[0])) * 0.5 - tb[0], 68 - (tb[3] - tb[1]) * 0.5 - tb[1]),
        title,
        fill=(255, 255, 255),
        font=f_title,
    )

    ink = hex_rgb("#1c2622")
    accent_b = hex_rgb("#24527a")
    accent_r = hex_rgb("#a03b2e")
    f_eq = load_font(FONT_BOLD_PATH, 28)
    f_sm = load_font(FONT_BOLD_PATH, 21)

    tri = [(72, 258), (236, 258), (72, 142)]
    d.polygon(tri, fill=hex_rgb("#dde8ee"), outline=accent_b, width=4)
    d.rectangle((72, 234, 96, 258), outline=accent_b, width=3)
    d.ellipse((81, 243, 87, 249), fill=accent_b)
    d.text((44, 190), "a", fill=ink, font=f_eq)
    d.text((146, 264), "b", fill=ink, font=f_eq)
    d.text((160, 176), "c", fill=accent_r, font=f_eq)
    d.text((266, 184), "a² + b² = c²", fill=ink, font=f_eq)
    d.line([(266, 228), (476, 228)], fill=hex_rgb("#aeb6b0"), width=2)

    ccx, ccy, cr = 148, 382, 62
    d.ellipse((ccx - cr, ccy - cr, ccx + cr, ccy + cr), fill=hex_rgb("#f4e8d8"), outline=accent_r, width=4)
    d.line([(ccx, ccy), (ccx + cr, ccy)], fill=ink, width=3)
    d.ellipse((ccx - 4, ccy - 4, ccx + 4, ccy + 4), fill=ink)
    d.text((ccx + 22, ccy - 30), "r", fill=ink, font=f_sm)
    d.text((266, 344), area_eq, fill=ink, font=f_eq)
    d.text((266, 386), circ_eq, fill=hex_rgb("#394842"), font=f_sm)

    ax_x, ax_y = 148, 574
    d.line([(58, ax_y), (238, ax_y)], fill=ink, width=3)
    d.line([(ax_x, 600), (ax_x, 474)], fill=ink, width=3)
    pts = [(ax_x + (k / 36.0) * 66.0, ax_y - ((k / 36.0) ** 2) * 84.0) for k in range(-36, 37)]
    d.line(pts, fill=accent_b, width=4)
    d.text((266, 502), "y = ax² + bx + c", fill=ink, font=f_sm)
    d.text((266, 540), "Δ = b² − 4ac", fill=accent_r, font=f_eq)

    path = os.path.join(OUT_DIR, f"notice-wzory-{lang}.webp")
    img.save(path, format="WEBP", quality=92)
    print(f"Saved {path} ({img.size})")


def generate_notice_dyzurni(lang):
    w, h = 360, 360
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    if lang == "pl":
        title = "DYŻURNI"
        names = ["1. A. Nowak", "2. M. Kowalski", "3. Z. Wiśniewska", "4. K. Zieliński"]
    else:
        title = "CLASS DUTY"
        names = ["1. A. Smith", "2. M. Brown", "3. E. Clark", "4. J. Taylor"]

    f_t = load_font(FONT_BOLD_PATH, 28)
    tb = d.textbbox((0, 0), title, font=f_t)
    # Pushed below top-center 3D push-pin
    d.text(
        ((w - (tb[2] - tb[0])) * 0.5 - tb[0], 74 - (tb[3] - tb[1]) * 0.5 - tb[1]),
        title,
        fill=hex_rgb("#362f1d"),
        font=f_t,
    )
    d.line([(44, 108), (w - 44, 108)], fill=hex_rgb("#7d7042"), width=3)

    f_n = load_font(FONT_BOLD_PATH, 23)
    for i, nm in enumerate(names):
        y = 142 + i * 48
        d.text((48, y), nm, fill=hex_rgb("#2e281a"), font=f_n)
        d.line([(44, y + 32), (w - 44, y + 32)], fill=hex_rgb("#b0a470"), width=2)

    path = os.path.join(OUT_DIR, f"notice-dyzurni-{lang}.webp")
    img.save(path, format="WEBP", quality=92)
    print(f"Saved {path} ({img.size})")


def generate_chalk_box_label(lang):
    w, h = 512, 256
    img = Image.new("RGB", (w, h), (255, 255, 255))
    d = ImageDraw.Draw(img)

    d.rectangle((0, 0, w, 78), fill=hex_rgb("#235182"))
    d.rectangle((0, 78, w, 90), fill=hex_rgb("#cb9b38"))

    t1 = "KREDA" if lang == "pl" else "SCHOOL"
    t2 = "SZKOLNA" if lang == "pl" else "CHALK"

    f_big = load_font(FONT_BOLD_PATH, 42)
    b1 = d.textbbox((0, 0), t1, font=f_big)
    d.text(
        ((w - (b1[2] - b1[0])) * 0.5 - b1[0], 39 - (b1[3] - b1[1]) * 0.5 - b1[1]),
        t1,
        fill=(255, 255, 255),
        font=f_big,
    )

    f_sm = load_font(FONT_BOLD_PATH, 32)
    b2 = d.textbbox((0, 0), t2, font=f_sm)
    d.text(
        ((w - (b2[2] - b2[0])) * 0.5 - b2[0], 138 - (b2[3] - b2[1]) * 0.5 - b2[1]),
        t2,
        fill=hex_rgb("#1c3f66"),
        font=f_sm,
    )

    swatches = ["#f4f2ec", "#82c4ee", "#e88b82", "#f0d46b", "#92cc98"]
    for i, c in enumerate(swatches):
        sx = 96 + i * 64
        d.rounded_rectangle((sx, 186, sx + 48, 214), radius=8, fill=hex_rgb(c), outline=hex_rgb("#888278"), width=2)

    path = os.path.join(OUT_DIR, f"chalk-box-{lang}.webp")
    img.save(path, format="WEBP", quality=92)
    print(f"Saved {path} ({img.size})")


def main():
    generate_earth_globe_map()
    generate_polish_clock_dial()
    for lang in ("pl", "en"):
        generate_notice_plan(lang)
        generate_notice_wzory(lang)
        generate_notice_dyzurni(lang)
        generate_chalk_box_label(lang)
    print("All chalkboard v3 textures & PL/EN multiply overlays generated cleanly.")


if __name__ == "__main__":
    main()

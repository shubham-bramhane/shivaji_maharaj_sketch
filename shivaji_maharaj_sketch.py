"""Chhatrapati Shivaji Maharaj — Live Charcoal Ink Sketch to Royal Color Fill."""

from __future__ import annotations

import argparse
import math
import os
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter, ImageFont

# -------- MAHARAJ SKETCH & COLOR SETTINGS --------
TITLE = "CHHATRAPATI SHIVAJI MAHARAJ"
SCENE = "RAIGAD_WARHORSE"
COLOR = "bhagwa_fire_wash"
TAGLINE = "Swarajya is not a dream, it is a legacy."
CLIMAX = "JAI SHIVRAY"
# -----------------------------------------------

DURATION = 22.00
DEFAULT_W = 540
DEFAULT_H = 960
TARGET_FPS = 60

BASE_DIR = Path(__file__).resolve().parent
REF_PATH = BASE_DIR / "shivaji_ref.png"
COLOR_REF_PATH = BASE_DIR / "shivaji_color_ref.png"

BG_CHARCOAL = (7, 8, 14)
IDE_BG = (9, 10, 18)
IDE_CARD = (13, 16, 28)
IDE_BAR = (17, 21, 37)
IDE_BORDER = (68, 72, 108)

BHAGWA = (255, 132, 18)
GOLD = (255, 204, 92)
CHAMPAGNE = (255, 240, 188)
IVORY = (242, 238, 230)
SKY = (147, 197, 253)
VIOLET = (167, 139, 250)
MINT = (94, 234, 212)
MUTED = (132, 142, 168)

FONT_CONSOLA = r"C:\Windows\Fonts\consola.ttf"
FONT_CONSOLAB = r"C:\Windows\Fonts\consolab.ttf"
FONT_GEORGIAB = r"C:\Windows\Fonts\georgiab.ttf"
FONT_GEORGIAI = r"C:\Windows\Fonts\georgiai.ttf"

THEMES: tuple[dict[str, object], ...] = (
    {
        "name": "Charcoal & Bhagwa Gold",
        "ink": (236, 232, 224),
        "ink_glow": (78, 76, 88),
        "gold": (255, 148, 28),
        "gold_glow": (185, 76, 12),
        "nib": (255, 224, 142),
        "brush_glow": (255, 178, 56),
        "title_fill": (248, 236, 206),
        "title_glow": (225, 138, 36),
        "climax_fill": (255, 224, 152),
        "climax_glow": (255, 118, 16),
    },
    {
        "name": "Raigad Midnight & Gold",
        "ink": (214, 226, 248),
        "ink_glow": (58, 76, 122),
        "gold": (255, 206, 86),
        "gold_glow": (188, 124, 24),
        "nib": (255, 242, 184),
        "brush_glow": (255, 214, 108),
        "title_fill": (232, 242, 255),
        "title_glow": (108, 168, 240),
        "climax_fill": (255, 236, 172),
        "climax_glow": (232, 158, 36),
    },
    {
        "name": "Maratha Parchment & Fire",
        "ink": (246, 228, 196),
        "ink_glow": (96, 72, 46),
        "gold": (255, 116, 24),
        "gold_glow": (195, 58, 8),
        "nib": (255, 212, 128),
        "brush_glow": (255, 132, 32),
        "title_fill": (255, 232, 192),
        "title_glow": (235, 108, 22),
        "climax_fill": (255, 216, 140),
        "climax_glow": (255, 92, 14),
    },
)

NEIGHBORS_8 = (
    (0, -1), (1, -1), (1, 0), (1, 1),
    (0, 1), (-1, 1), (-1, 0), (-1, -1),
)


@dataclass(frozen=True)
class SketchStroke:
    points_norm: np.ndarray
    cum_len: np.ndarray
    total_len: float
    is_bhagwa: bool


def clamp01(val: float) -> float:
    return 0.0 if val < 0.0 else (1.0 if val > 1.0 else val)


def smoothstep(edge0: float, edge1: float, x: float) -> float:
    if edge1 <= edge0:
        return 1.0 if x >= edge1 else 0.0
    t = clamp01((x - edge0) / (edge1 - edge0))
    return t * t * (3.0 - 2.0 * t)


def ease_out_cubic(t: float) -> float:
    t = clamp01(t)
    u = 1.0 - t
    return 1.0 - u * u * u


def ease_in_out_cubic(t: float) -> float:
    t = clamp01(t)
    return 4.0 * t * t * t if t < 0.5 else 1.0 - ((-2.0 * t + 2.0) ** 3) * 0.5


def load_pil_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    try:
        return ImageFont.truetype(path, max(8, int(size)))
    except OSError:
        return ImageFont.load_default()


def make_glow_banner(
    width: int,
    height: int,
    text: str,
    font_path: str,
    font_size: int,
    fill_rgb: tuple[int, int, int],
    glow_rgb: tuple[int, int, int],
    blur_radius: float,
) -> pygame.Surface:
    """Render centered typography with Gaussian bloom onto opaque black RGB surface."""
    base_glow = Image.new("RGB", (width, height), (0, 0, 0))
    draw_g = ImageDraw.Draw(base_glow)
    font = load_pil_font(font_path, font_size)
    cx, cy = width // 2, height // 2

    draw_g.text((cx, cy), text, font=font, fill=glow_rgb, anchor="mm")
    b1 = base_glow.filter(ImageFilter.GaussianBlur(radius=blur_radius))
    b2 = base_glow.filter(ImageFilter.GaussianBlur(radius=blur_radius * 2.0))
    arr = np.clip(
        np.asarray(b1, dtype=np.float32) * 1.25 + np.asarray(b2, dtype=np.float32) * 0.78,
        0.0,
        255.0,
    ).astype(np.uint8)
    crisp = Image.fromarray(arr, mode="RGB")
    ImageDraw.Draw(crisp).text((cx, cy), text, font=font, fill=fill_rgb, anchor="mm")
    arr_hw = np.asarray(crisp, dtype=np.uint8)
    return pygame.surfarray.make_surface(np.transpose(arr_hw, (1, 0, 2)))


def make_radial_glow_surface(
    size: int, inner_rgb: tuple[int, int, int], outer_rgb: tuple[int, int, int], core_exp: float = 14.0
) -> pygame.Surface:
    """Create an opaque pure-black additive glow sprite for Pygame BLEND_RGB_ADD."""
    half = size / 2.0
    yy, xx = np.mgrid[0:size, 0:size].astype(np.float32)
    dx = (xx - half + 0.5) / half
    dy = (yy - half + 0.5) / half
    r = np.sqrt(dx * dx + dy * dy)
    edge = 1.0 - np.clip((r - 0.60) / 0.40, 0.0, 1.0)
    edge = edge * edge * (3.0 - 2.0 * edge)
    core = np.exp(-r * r * core_exp)
    halo = np.exp(-r * r * 3.2) * edge
    rgb = np.zeros((size, size, 3), dtype=np.uint8)
    for c in range(3):
        rgb[:, :, c] = np.clip(core * inner_rgb[c] + halo * outer_rgb[c], 0.0, 255.0).astype(np.uint8)
    return pygame.surfarray.make_surface(np.transpose(rgb, (1, 0, 2)))


def _zhang_suen_thin(binary: np.ndarray, max_iters: int = 12) -> np.ndarray:
    """Fast vectorized Zhang-Suen morphological skeletonization on 2D bool array."""
    img = binary.copy()
    img[0, :] = img[-1, :] = img[:, 0] = img[:, -1] = False

    for _ in range(max_iters):
        changed = False
        for step in (0, 1):
            p2 = img[:-2, 1:-1]
            p3 = img[:-2, 2:]
            p4 = img[1:-1, 2:]
            p5 = img[2:, 2:]
            p6 = img[2:, 1:-1]
            p7 = img[2:, :-2]
            p8 = img[1:-1, :-2]
            p9 = img[:-2, :-2]
            center = img[1:-1, 1:-1]

            nb = p2.astype(np.uint8) + p3 + p4 + p5 + p6 + p7 + p8 + p9
            transitions = (
                ((~p2) & p3).astype(np.uint8)
                + ((~p3) & p4)
                + ((~p4) & p5)
                + ((~p5) & p6)
                + ((~p6) & p7)
                + ((~p7) & p8)
                + ((~p8) & p9)
                + ((~p9) & p2)
            )
            if step == 0:
                cond = center & (nb >= 2) & (nb <= 6) & (transitions == 1) & (~(p2 & p4 & p6)) & (~(p4 & p6 & p8))
            else:
                cond = center & (nb >= 2) & (nb <= 6) & (transitions == 1) & (~(p2 & p4 & p8)) & (~(p2 & p6 & p8))

            if np.any(cond):
                img[1:-1, 1:-1][cond] = False
                changed = True
        if not changed:
            break
    return img


def _smooth_polyline(pts: np.ndarray) -> np.ndarray:
    """Apply gentle 2-pass 3-point curve smoothing while anchoring endpoints."""
    if len(pts) < 4:
        return pts
    out = pts.astype(np.float32).copy()
    for _ in range(2):
        out[1:-1] = 0.25 * out[:-2] + 0.50 * out[1:-1] + 0.25 * out[2:]
    return out


def extract_shivaji_assets(
    ref_path: Path, color_path: Path, target_w: int, target_h: int
) -> tuple[list[SketchStroke], tuple[float, float], np.ndarray, np.ndarray, np.ndarray]:
    """Trace ink strokes + load aligned royal color painting & organic paint-wash distance field."""
    tw, th = 540, 960
    with Image.open(ref_path) as raw:
        rgb_trace = raw.convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
    with Image.open(color_path) as craw:
        rgb_color = craw.convert("RGB").resize((target_w, target_h), Image.Resampling.LANCZOS)

    arr = np.asarray(rgb_trace, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    warm = np.clip(arr[:, :, 0] - arr[:, :, 2], 0.0, 255.0)

    # Locate Bhagwa focal centroid (Maharaj Pagdi/Tilak/sash) in upper-center warrior zone
    col_hw = np.asarray(rgb_color, dtype=np.float32)
    tx0, tx1 = int(target_w * 0.25), int(target_w * 0.75)
    ty0, ty1 = int(target_h * 0.18), int(target_h * 0.55)
    roi_warm = np.clip(col_hw[ty0:ty1, tx0:tx1, 0] - col_hw[ty0:ty1, tx0:tx1, 2], 0.0, 255.0)
    t_mask = (roi_warm > 40.0) & (col_hw[ty0:ty1, tx0:tx1, 0] > 75.0)
    if np.any(t_mask):
        tys, txs = np.where(t_mask)
        tw_vals = roi_warm[tys, txs]
        tilak_cy = (ty0 + float(np.average(tys, weights=tw_vals))) / target_h
        tilak_cx = (tx0 + float(np.average(txs, weights=tw_vals))) / target_w
    else:
        tilak_cx, tilak_cy = 0.58, 0.34

    # Color painting arrays stored in Pygame (W, H, 3) axis layout for fast vectorized compositing
    col_lum = 0.299 * col_hw[:, :, 0] + 0.587 * col_hw[:, :, 1] + 0.114 * col_hw[:, :, 2]
    # Smooth portrait presence mask (0 on dark background, 1 inside painted robes/face/pagdi/horse)
    sil_img = Image.fromarray(np.clip((col_lum - 6.0) * 8.0, 0, 255).astype(np.uint8), mode="L")
    sil_blur = sil_img.filter(ImageFilter.GaussianBlur(radius=max(2.0, target_w * 0.005)))
    color_alpha_wh = np.transpose(np.clip(np.asarray(sil_blur, dtype=np.float32) / 220.0, 0.0, 1.0))
    color_wh = np.transpose(np.clip(col_hw * 1.05, 0.0, 255.0), (1, 0, 2)).astype(np.float32)

    # Organic fluid paint-wash distance field radiating across full warhorse & warrior silhouette
    rng = np.random.default_rng(1674)
    noise_low = Image.fromarray(rng.integers(0, 256, size=(32, 18), dtype=np.uint8), mode="L")
    noise_smooth = np.asarray(noise_low.resize((target_w, target_h), Image.Resampling.BICUBIC), dtype=np.float32) / 255.0
    yy, xx = np.mgrid[0:target_h, 0:target_w].astype(np.float32)
    dist = np.hypot((xx - tilak_cx * target_w) / (target_w * 0.96), (yy - tilak_cy * target_h) / (target_h * 0.64))
    wash_hw = np.clip(dist + (noise_smooth - 0.5) * 0.22, 0.0, 1.0).astype(np.float32)
    wash_wh = np.transpose(wash_hw)

    # Trace 1px continuous ink skeleton from shivaji_ref.png
    binary = lum > 35.0
    skel = _zhang_suen_thin(binary, max_iters=14)
    ys, xs = np.where(skel)
    skel_set = set(zip(xs.tolist(), ys.tolist()))

    deg_map: dict[tuple[int, int], int] = {
        pt: sum(1 for dx, dy in NEIGHBORS_8 if (pt[0] + dx, pt[1] + dy) in skel_set)
        for pt in skel_set
    }
    endpoints = sorted([p for p, d in deg_map.items() if d == 1], key=lambda p: (p[1], p[0]))
    others = sorted([p for p, d in deg_map.items() if d != 1], key=lambda p: (p[1], p[0]))

    visited: set[tuple[int, int]] = set()
    raw_chains: list[list[tuple[int, int]]] = []

    for seed in endpoints + others:
        if seed in visited:
            continue
        chain = [seed]
        visited.add(seed)
        prev_dx, prev_dy = 0.0, 0.0
        cur = seed

        while True:
            cx, cy = cur
            candidates: list[tuple[float, tuple[int, int]]] = []
            for dx, dy in NEIGHBORS_8:
                nxt = (cx + dx, cy + dy)
                if nxt in skel_set and nxt not in visited:
                    step_len = math.hypot(dx, dy)
                    if prev_dx == 0.0 and prev_dy == 0.0:
                        score = -step_len
                    else:
                        dot = (dx * prev_dx + dy * prev_dy) / (step_len * math.hypot(prev_dx, prev_dy))
                        score = dot - 0.08 * step_len
                    candidates.append((score, nxt))

            if not candidates:
                break
            candidates.sort(key=lambda item: item[0], reverse=True)
            best_nxt = candidates[0][1]
            ndx = best_nxt[0] - cx
            ndy = best_nxt[1] - cy
            prev_dx = 0.65 * prev_dx + 0.35 * ndx if (prev_dx or prev_dy) else float(ndx)
            prev_dy = 0.65 * prev_dy + 0.35 * ndy if (prev_dx or prev_dy) else float(ndy)
            visited.add(best_nxt)
            chain.append(best_nxt)
            cur = best_nxt

        if len(chain) >= 4:
            raw_chains.append(chain)

    strokes: list[SketchStroke] = []
    for chain in raw_chains:
        pts_px = np.array(chain, dtype=np.float32)
        mean_warm = float(np.mean([warm[y, x] for x, y in chain]))
        is_bhagwa = mean_warm > 24.0

        smoothed = _smooth_polyline(pts_px)
        norm = np.empty_like(smoothed)
        norm[:, 0] = smoothed[:, 0] / float(tw)
        norm[:, 1] = smoothed[:, 1] / float(th)

        diffs = np.diff(norm, axis=0)
        seg_lens = np.hypot(diffs[:, 0], diffs[:, 1])
        cum = np.concatenate([np.array([0.0], dtype=np.float32), np.cumsum(seg_lens)])
        total_len = float(cum[-1])
        if total_len > 1e-4:
            strokes.append(SketchStroke(norm, cum, total_len, is_bhagwa))

    def sort_key(st: SketchStroke) -> tuple[int, float, float]:
        cy = float(st.points_norm[0, 1])
        cx = float(st.points_norm[0, 0])
        if st.is_bhagwa:
            return (3, cy, cx)
        if st.total_len >= 0.065:
            return (0, -st.total_len, cy)
        if st.total_len >= 0.020:
            return (1, cy, cx)
        return (2, cy, cx)

    strokes.sort(key=sort_key)
    return strokes, (tilak_cx, tilak_cy), color_wh, color_alpha_wh, wash_wh


class ShivajiSketchEngine:
    """Live Charcoal Sketch -> Royal Bhagwa & Gold Color-Wash Painting Engine."""

    def __init__(
        self,
        width: int = DEFAULT_W,
        height: int = DEFAULT_H,
        ref_path: Path = REF_PATH,
        color_path: Path = COLOR_REF_PATH,
    ) -> None:
        self.w = int(width)
        self.h = int(height)
        self.scale = self.w / 540.0
        self.theme_idx = 0

        (
            self.strokes,
            self.tilak_norm,
            self.color_wh,
            self.color_alpha_wh,
            self.wash_wh,
        ) = extract_shivaji_assets(ref_path, color_path, self.w, self.h)

        self.tx = self.tilak_norm[0] * self.w
        self.ty = self.tilak_norm[1] * self.h

        self.strokes_px: list[np.ndarray] = [
            np.column_stack([s.points_norm[:, 0] * self.w, s.points_norm[:, 1] * self.h]).astype(np.float32)
            for s in self.strokes
        ]
        weights = np.array(
            [s.total_len * (1.40 if s.is_bhagwa else 1.0) + 0.005 for s in self.strokes],
            dtype=np.float64,
        )
        self.total_draw_weight = float(weights.sum())
        cum_w = np.cumsum(weights)
        self.stroke_w_start = np.concatenate([[0.0], cum_w[:-1]])
        self.stroke_w_end = cum_w

        print(
            f"Extracted {len(self.strokes)} continuous Maharaj strokes + Royal Color Paint-Wash | "
            f"Bhagwa focal=({self.tilak_norm[0]:.4f}, {self.tilak_norm[1]:.4f})"
        )

        self._work_surf = pygame.Surface((self.w, self.h))
        self._init_embers()
        self._init_paper_and_glows()
        self._init_ide_data()
        self._init_typography()

    def _init_embers(self) -> None:
        rng = np.random.default_rng(1680)
        n = 75
        self.emb_x0 = rng.uniform(0.05 * self.w, 0.95 * self.w, size=n).astype(np.float32)
        self.emb_y0 = rng.uniform(0.15 * self.h, 1.05 * self.h, size=n).astype(np.float32)
        self.emb_vy = rng.uniform(36.0, 92.0, size=n).astype(np.float32) * self.scale
        self.emb_sway = rng.uniform(8.0, 22.0, size=n).astype(np.float32) * self.scale
        self.emb_phase = rng.uniform(0.0, math.tau, size=n).astype(np.float32)
        self.emb_rad = rng.uniform(1.1, 2.4, size=n).astype(np.float32) * self.scale
        self.emb_is_gold = rng.random(n) < 0.45

    def _draw_battle_embers(self, surf: pygame.Surface, t_rel: float, alpha: float) -> None:
        if alpha <= 0.02:
            return
        for i in range(self.emb_x0.size):
            ex = int(self.emb_x0[i] + math.sin(t_rel * 2.1 + float(self.emb_phase[i])) * float(self.emb_sway[i]))
            ey = int(self.h - ((self.h - float(self.emb_y0[i]) + float(self.emb_vy[i]) * t_rel) % (self.h * 1.05)))
            r = max(1, int(round(float(self.emb_rad[i]))))
            col = GOLD if self.emb_is_gold[i] else BHAGWA
            glow_c = tuple(int(c * 0.42 * alpha) for c in col)
            core_c = tuple(int(c * alpha) for c in CHAMPAGNE)
            pygame.draw.circle(surf, glow_c, (ex, ey), r + max(1, int(self.scale)))
            pygame.draw.circle(surf, core_c, (ex, ey), r)

    def cycle_theme(self) -> None:
        self.theme_idx = (self.theme_idx + 1) % len(THEMES)

    @property
    def theme(self) -> dict[str, object]:
        return THEMES[self.theme_idx]

    def _init_paper_and_glows(self) -> None:
        rng = np.random.default_rng(1674)
        yy, xx = np.mgrid[0:self.h, 0:self.w].astype(np.float32)
        nx = (xx - self.w * 0.50) / (self.w * 0.60)
        ny = (yy - self.h * 0.48) / (self.h * 0.36)
        lamp = np.exp(-(nx * nx + ny * ny) * 1.40)

        grain = rng.normal(0.0, 2.0, size=(self.h, self.w)).astype(np.float32)
        paper = np.zeros((self.h, self.w, 3), dtype=np.float32)
        paper[:, :, 0] = BG_CHARCOAL[0] + lamp * 11.0 + grain
        paper[:, :, 1] = BG_CHARCOAL[1] + lamp * 10.0 + grain
        paper[:, :, 2] = BG_CHARCOAL[2] + lamp * 16.0 + grain

        sx = rng.integers(0, self.w, size=70)
        sy = rng.integers(0, self.h, size=70)
        sb = rng.uniform(20.0, 58.0, size=70)
        paper[sy, sx, 0] += sb
        paper[sy, sx, 1] += sb * 0.85
        paper[sy, sx, 2] += sb * 0.65

        paper_u8 = np.clip(paper, 0.0, 255.0).astype(np.uint8)
        self.paper_wh = np.transpose(paper_u8, (1, 0, 2))
        self.paper_surf = pygame.surfarray.make_surface(self.paper_wh)

        # Pre-baked full-painted royal surface (clean matte grain + rich painting, zero wireframe overlap)
        ca = self.color_alpha_wh[:, :, None]
        painted = np.clip(self.paper_wh.astype(np.float32) * (1.0 - ca) + self.color_wh * ca, 0.0, 255.0).astype(np.uint8)
        self.painted_full_surf = pygame.surfarray.make_surface(painted)

        nib_sz = max(36, int(self.w * 0.12))
        tilak_sz = max(100, int(self.w * 0.32))
        self.nib_flares: list[pygame.Surface] = []
        self.tilak_flares: list[pygame.Surface] = []
        for th in THEMES:
            g_col = th["gold"]  # type: ignore[arg-type]
            g_out = th["gold_glow"]  # type: ignore[arg-type]
            n_col = th["nib"]  # type: ignore[arg-type]
            self.nib_flares.append(make_radial_glow_surface(nib_sz, n_col, g_col, core_exp=18.0))
            self.tilak_flares.append(make_radial_glow_surface(tilak_sz, CHAMPAGNE, g_out, core_exp=12.0))

    def _init_ide_data(self) -> None:
        self.font_ui = pygame.font.Font(FONT_CONSOLAB, max(10, int(12.5 * self.scale)))
        self.font_code = pygame.font.Font(FONT_CONSOLA, max(11, int(12.8 * self.scale)))
        self.font_stat = pygame.font.Font(FONT_CONSOLAB, max(10, int(11.5 * self.scale)))

        self.code_lines: list[list[tuple[str, tuple[int, int, int]]]] = [
            [("# shivaji_maharaj.py -- Veera Skanda Edition", MUTED)],
            [("from ", VIOLET), ("sketchbook ", IVORY), ("import ", VIOLET), ("Canvas, InkPen, Paint", SKY)],
            [("", IVORY)],
            [("TITLE   ", SKY), ("= ", IVORY), (f'"{TITLE}"', GOLD)],
            [("SCENE   ", SKY), ("= ", IVORY), (f'"{SCENE}"', MINT)],
            [("COLOR   ", SKY), ("= ", IVORY), (f'"{COLOR}"', BHAGWA)],
            [("", IVORY)],
            [("def ", VIOLET), ("paint_maharaj", SKY), ("(title):", IVORY)],
            [("    paper   = Canvas.charcoal(", IVORY), ('"#07080E"', GOLD), (")", IVORY)],
            [("    strokes = InkPen.trace(", IVORY), ('"shivaji_ref.png"', GOLD), (")", IVORY)],
            [("    wash    = Paint.oil(", IVORY), ('"shivaji_color_ref.png"', BHAGWA), (")", IVORY)],
            [("    paper.draw(strokes).fill_color(wash)", SKY)],
            [("    ", IVORY), ("return ", VIOLET), ("paper.embers(bhagwa=True)", SKY)],
            [("", IVORY)],
            [("paint_maharaj(TITLE)", MINT)],
        ]
        self.total_chars = sum(sum(len(seg[0]) for seg in line) for line in self.code_lines)

    def _init_typography(self) -> None:
        ban_h = max(64, int(self.h * 0.10))
        self.hook_banners: list[pygame.Surface] = []
        self.top_banners: list[pygame.Surface] = []
        self.tag_banners: list[pygame.Surface] = []
        self.climax_banners: list[pygame.Surface] = []

        for th in THEMES:
            t_fill = th["title_fill"]  # type: ignore[arg-type]
            t_glow = th["title_glow"]  # type: ignore[arg-type]
            c_fill = th["climax_fill"]  # type: ignore[arg-type]
            c_glow = th["climax_glow"]  # type: ignore[arg-type]

            self.hook_banners.append(
                make_glow_banner(
                    self.w, ban_h, CLIMAX, FONT_GEORGIAB, int(29 * self.scale),
                    c_fill, c_glow, max(3.0, 4.0 * self.scale),
                )
            )
            self.top_banners.append(
                make_glow_banner(
                    self.w, ban_h, TITLE, FONT_GEORGIAB, int(18.5 * self.scale),
                    t_fill, t_glow, max(2.4, 3.2 * self.scale),
                )
            )
            self.tag_banners.append(
                make_glow_banner(
                    self.w, ban_h, TAGLINE, FONT_GEORGIAI, int(19 * self.scale),
                    (232, 232, 240), VIOLET, max(2.2, 3.0 * self.scale),
                )
            )
            self.climax_banners.append(
                make_glow_banner(
                    self.w, ban_h, CLIMAX, FONT_GEORGIAB, int(28 * self.scale),
                    c_fill, c_glow, max(3.0, 4.0 * self.scale),
                )
            )

    def _blit_scaled_additive(
        self, target: pygame.Surface, sprite: pygame.Surface, x: int, y: int, alpha: float
    ) -> None:
        if alpha <= 0.01:
            return
        if alpha >= 0.99:
            target.blit(sprite, (x, y), special_flags=pygame.BLEND_RGB_ADD)
            return
        arr = (pygame.surfarray.pixels3d(sprite).astype(np.float32) * alpha).astype(np.uint8)
        tmp = pygame.surfarray.make_surface(arr)
        target.blit(tmp, (x, y), special_flags=pygame.BLEND_RGB_ADD)

    def _render_ide_scene(self, surf: pygame.Surface, t: float) -> None:
        """Render Fullscreen Obsidian Sketchbook IDE with animated [ Sketch ] click."""
        surf.fill(IDE_BG)
        fade = smoothstep(0.95, 1.22, t) * (1.0 - smoothstep(5.00, 5.48, t))
        if fade <= 0.01:
            return

        mx = int(self.w * 0.055)
        cy = int(self.h * 0.13)
        cw = self.w - 2 * mx
        ch = int(self.h * 0.72)
        card = pygame.Rect(mx, cy, cw, ch)
        rad = max(10, int(16 * self.scale))
        bw = max(1, int(round(1.3 * self.scale)))

        pygame.draw.rect(surf, IDE_CARD, card, border_radius=rad)
        pygame.draw.rect(surf, tuple(int(c * fade) for c in IDE_BORDER), card, width=bw, border_radius=rad)

        bar_h = int(50 * self.scale)
        bar_rect = pygame.Rect(mx, cy, cw, bar_h)
        pygame.draw.rect(surf, IDE_BAR, bar_rect, border_top_left_radius=rad, border_top_right_radius=rad)
        pygame.draw.line(surf, tuple(int(c * 0.65 * fade) for c in IDE_BORDER), (mx, cy + bar_h), (mx + cw, cy + bar_h), bw)

        dot_y = cy + bar_h // 2
        for di, dcol in enumerate((BHAGWA, GOLD, MINT)):
            pygame.draw.circle(surf, tuple(int(c * fade) for c in dcol), (mx + int((20 + di * 16) * self.scale), dot_y), max(3, int(4.5 * self.scale)))

        tab_lbl = self.font_ui.render("shivaji_maharaj.py", True, tuple(int(c * fade) for c in IVORY))
        surf.blit(tab_lbl, (mx + int(76 * self.scale), dot_y - tab_lbl.get_height() // 2))

        btn_w = int(106 * self.scale)
        btn_h = int(30 * self.scale)
        btn_rect = pygame.Rect(card.right - btn_w - int(16 * self.scale), dot_y - btn_h // 2, btn_w, btn_h)
        click_dt = t - 4.65
        is_clicked = 0.0 <= click_dt <= 0.35
        btn_col = GOLD if is_clicked else BHAGWA
        pygame.draw.rect(surf, tuple(int(c * 0.22 * fade) for c in btn_col), btn_rect, border_radius=max(6, int(8 * self.scale)))
        pygame.draw.rect(surf, tuple(int(c * fade) for c in btn_col), btn_rect, width=bw, border_radius=max(6, int(8 * self.scale)))
        run_lbl = self.font_ui.render("[ Sketch ]", True, tuple(int(c * fade) for c in btn_col))
        surf.blit(run_lbl, (btn_rect.centerx - run_lbl.get_width() // 2, btn_rect.centery - run_lbl.get_height() // 2))

        code_x0 = mx + int(20 * self.scale)
        code_y0 = cy + bar_h + int(22 * self.scale)
        line_h = int(28 * self.scale)

        type_frac = ease_out_cubic(clamp01((t - 1.05) / 2.60))
        chars_allowed = int(type_frac * self.total_chars)
        chars_used = 0

        if chars_allowed > 75:
            hl_rect = pygame.Rect(mx + int(8 * self.scale), code_y0 + 4 * line_h - int(4 * self.scale), cw - int(16 * self.scale), line_h)
            pygame.draw.rect(surf, (30, 22, 38), hl_rect, border_radius=6)

        for l_idx, segments in enumerate(self.code_lines):
            cur_x = code_x0
            cur_y = code_y0 + l_idx * line_h
            for seg_text, seg_col in segments:
                if chars_used >= chars_allowed:
                    break
                take = min(len(seg_text), chars_allowed - chars_used)
                chars_used += take
                if take > 0:
                    piece = seg_text[:take]
                    txt_s = self.font_code.render(piece, True, tuple(int(c * fade) for c in seg_col))
                    surf.blit(txt_s, (cur_x, cur_y))
                    cur_x += txt_s.get_width()
            if chars_used >= chars_allowed:
                if int(t * 6.0) % 2 == 0 and t < 4.50:
                    pygame.draw.rect(
                        surf,
                        tuple(int(c * fade) for c in BHAGWA),
                        (cur_x + int(2 * self.scale), cur_y + int(2 * self.scale), max(4, int(6 * self.scale)), int(15 * self.scale)),
                    )
                break

        term_h = int(74 * self.scale)
        term_top = card.bottom - term_h
        pygame.draw.rect(surf, IDE_BAR, (mx, term_top, cw, term_h), border_bottom_left_radius=rad, border_bottom_right_radius=rad)
        pygame.draw.line(surf, tuple(int(c * 0.65 * fade) for c in IDE_BORDER), (mx, term_top), (mx + cw, term_top), bw)

        if t < 4.65:
            st_txt = "> Ready  --  Sketch + Royal Color Wash  |  Click [ Sketch ]"
            st_col = MUTED
        else:
            st_txt = "> Sketching & Painting Maharaj...  [OK]"
            st_col = GOLD
        surf.blit(self.font_stat.render(st_txt, True, tuple(int(c * fade) for c in st_col)), (code_x0, term_top + int(24 * self.scale)))

        if 3.80 <= t <= 5.10:
            glide = ease_in_out_cubic(clamp01((t - 3.85) / 0.80))
            sx0, sy0 = code_x0 + int(150 * self.scale), code_y0 + 14 * line_h
            tx, ty = float(btn_rect.centerx + int(6 * self.scale)), float(btn_rect.centery + int(4 * self.scale))
            cx_cur = int(sx0 + (tx - sx0) * glide)
            cy_cur = int(sy0 + (ty - sy0) * glide)
            if 0.0 <= click_dt <= 0.42:
                rp = clamp01(click_dt / 0.42)
                ring_r = int((10 + 36 * rp) * self.scale)
                pygame.draw.circle(
                    surf,
                    tuple(int(c * (1.0 - rp) * fade) for c in GOLD),
                    (int(btn_rect.centerx), int(btn_rect.centery)),
                    ring_r,
                    max(1, int(2.2 * self.scale)),
                )
            pts = [
                (cx_cur, cy_cur),
                (cx_cur, cy_cur + int(18 * self.scale)),
                (cx_cur + int(5 * self.scale), cy_cur + int(13 * self.scale)),
                (cx_cur + int(13 * self.scale), cy_cur + int(12 * self.scale)),
            ]
            pygame.draw.polygon(surf, (255, 255, 255), pts)
            pygame.draw.polygon(surf, (20, 28, 48), pts, max(1, int(1.4 * self.scale)))

    def _draw_strokes(
        self, surf: pygame.Surface, progress: float, global_alpha: float
    ) -> tuple[float, float, bool] | None:
        """Draw continuous anti-aliased ink polylines up to normalized progress [0, 1]."""
        if global_alpha <= 0.01 or progress <= 0.0:
            return None

        th = self.theme
        ink_col = tuple(int(c * global_alpha) for c in th["ink"])  # type: ignore[arg-type]
        ink_glow = tuple(int(c * global_alpha) for c in th["ink_glow"])  # type: ignore[arg-type]
        gold_col = tuple(int(c * global_alpha) for c in th["gold"])  # type: ignore[arg-type]
        gold_glow = tuple(int(c * global_alpha) for c in th["gold_glow"])  # type: ignore[arg-type]

        target_w = clamp01(progress) * self.total_draw_weight
        glow_w = max(2, int(round(2.8 * self.scale)))
        bhagwa_w = max(2, int(round(2.0 * self.scale)))
        ink_w = max(2, int(round(1.3 * self.scale)))
        active_tip: tuple[float, float, bool] | None = None

        for idx, st in enumerate(self.strokes):
            w0 = float(self.stroke_w_start[idx])
            w1 = float(self.stroke_w_end[idx])
            if target_w <= w0:
                break

            pts = self.strokes_px[idx]
            col = gold_col if st.is_bhagwa else ink_col
            g_col = gold_glow if st.is_bhagwa else ink_glow

            if target_w >= w1:
                pts_list = pts.tolist()
                if self.scale >= 1.5 or st.is_bhagwa:
                    pygame.draw.lines(surf, g_col, False, pts_list, glow_w)
                if st.is_bhagwa and bhagwa_w > 1:
                    pygame.draw.lines(surf, col, False, pts_list, bhagwa_w)
                elif self.scale >= 1.8:
                    pygame.draw.lines(surf, col, False, pts_list, ink_w)
                else:
                    pygame.draw.aalines(surf, col, False, pts_list)
            else:
                frac = clamp01((target_w - w0) / max(1e-6, w1 - w0))
                target_len = frac * st.total_len
                k = int(np.searchsorted(st.cum_len, target_len, side="right"))
                k = max(1, min(len(pts) - 1, k))

                seg_start = float(st.cum_len[k - 1])
                seg_end = float(st.cum_len[k])
                seg_u = clamp01((target_len - seg_start) / max(1e-6, seg_end - seg_start))
                tip = pts[k - 1] * (1.0 - seg_u) + pts[k] * seg_u

                drawn_pts = np.vstack([pts[:k], tip[None, :]]).tolist()
                if len(drawn_pts) >= 2:
                    if self.scale >= 1.5 or st.is_bhagwa:
                        pygame.draw.lines(surf, g_col, False, drawn_pts, glow_w)
                    if st.is_bhagwa and bhagwa_w > 1:
                        pygame.draw.lines(surf, col, False, drawn_pts, bhagwa_w)
                    elif self.scale >= 1.8:
                        pygame.draw.lines(surf, col, False, drawn_pts, ink_w)
                    else:
                        pygame.draw.aalines(surf, col, False, drawn_pts)

                active_tip = (float(tip[0]), float(tip[1]), st.is_bhagwa)
                break

        return active_tip

    def _apply_color_wash_wave(self, surf: pygame.Surface, wave_p: float, brush_rgb: tuple[int, int, int]) -> None:
        """Composite the sweeping organic paint-wash wave & golden brush frontier cleanly onto surf."""
        # Normalized front sweeping -0.10 -> 1.15 across Maharaj's portrait
        front = -0.10 + clamp01(wave_p) * 1.25
        paint_wave = np.clip((front - self.wash_wh) / 0.14, 0.0, 1.0)
        eff_mask = (paint_wave * self.color_alpha_wh)[:, :, None]

        # Glowing golden brush frontier strictly along Maharaj's painted region (zero glow in empty black sky!)
        frontier = np.exp(-((self.wash_wh - front) / 0.036) ** 2) * self.color_alpha_wh
        glow_vec = np.array(brush_rgb, dtype=np.float32) * 0.72

        cur_arr = pygame.surfarray.pixels3d(surf).astype(np.float32)
        blended = cur_arr * (1.0 - eff_mask) + self.color_wh * eff_mask + frontier[:, :, None] * glow_vec[None, None, :]
        pygame.surfarray.blit_array(surf, np.clip(blended, 0.0, 255.0).astype(np.uint8))

    def _render_sketch_scene(self, surf: pygame.Surface, t: float) -> None:
        """Render Hook, Live Pen Sketch (5.35-14.40s), Color Wash (14.40-18.60s) & Climax."""
        th = self.theme

        if t < 1.00:
            hook_alpha = 1.0 - smoothstep(0.66, 1.00, t)
            surf.blit(self.painted_full_surf, (0, 0))
            self._draw_battle_embers(surf, t, 0.80 * hook_alpha)
            tf = self.tilak_flares[self.theme_idx]
            self._blit_scaled_additive(
                surf, tf, int(self.tx - tf.get_width() // 2), int(self.ty - tf.get_height() // 2), 0.34 * hook_alpha
            )
            self._blit_scaled_additive(surf, self.hook_banners[self.theme_idx], 0, int(self.h * 0.835), hook_alpha)
            if hook_alpha < 0.99:
                fv = int(255 * hook_alpha)
                veil = pygame.Surface((self.w, self.h))
                veil.fill((fv, fv, fv))
                surf.blit(veil, (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            return

        # Damped micro-impact warrior-drum shake right at Veera Skanda drop (14.40s -> 14.88s)
        dx_shake, dy_shake = 0, 0
        if 14.40 <= t <= 14.88:
            ds = t - 14.40
            amp = math.exp(-ds * 8.5) * 4.2 * self.scale
            dx_shake = int(round(math.sin(ds * 52.0) * amp))
            dy_shake = int(round(math.cos(ds * 43.0) * amp * 0.7))

        target = self._work_surf if (dx_shake or dy_shake) else surf

        if t >= 18.65:
            target.blit(self.painted_full_surf, (0, 0))
        else:
            target.blit(self.paper_surf, (0, 0))
            draw_fade_in = smoothstep(5.00, 5.45, t)
            draw_p = clamp01((t - 5.35) / 9.05)
            draw_p = 0.86 * draw_p + 0.14 * smoothstep(0.0, 1.0, draw_p)

            tip_info = self._draw_strokes(target, draw_p, draw_fade_in)

            # Live Glowing Bhagwa-Gold Stylus Pen Nib (5.35s -> 14.40s)
            if tip_info is not None and 5.35 <= t <= 14.42:
                tx, ty, _ = tip_info
                nib = self.nib_flares[self.theme_idx]
                self._blit_scaled_additive(
                    target, nib, int(tx - nib.get_width() // 2), int(ty - nib.get_height() // 2), 0.92 * draw_fade_in
                )
                n_col = th["nib"]  # type: ignore[arg-type]
                arm = max(5, int(8 * self.scale))
                pygame.draw.line(target, n_col, (int(tx - arm), int(ty)), (int(tx + arm), int(ty)), max(1, int(self.scale)))
                pygame.draw.line(target, n_col, (int(tx), int(ty - arm)), (int(tx), int(ty + arm)), max(1, int(self.scale)))
                for m in range(4):
                    ang = t * 7.5 + m * 1.57
                    mx = tx + math.cos(ang) * (5 + m * 3.5) * self.scale
                    my = ty + math.sin(ang) * (5 + m * 3.5) * self.scale
                    pygame.draw.circle(target, BHAGWA, (int(mx), int(my)), max(1, int(1.5 * self.scale)))

            # Stage 2: Slow Dramatic Liquid-Gold & Bhagwa Paint-Wash Color Fill (14.40s -> 18.60s)
            if t >= 14.40:
                wave_p = ease_in_out_cubic(clamp01((t - 14.40) / 4.20))
                self._apply_color_wash_wave(target, wave_p, th["brush_glow"])  # type: ignore[arg-type]

        # Rising Fiery Bhagwa Battle Embers & Royal Halo (14.40s+)
        if t >= 14.40:
            emb_a = smoothstep(14.40, 15.30, t)
            self._draw_battle_embers(target, t - 14.40, 0.85 * emb_a)

            ignite = smoothstep(14.45, 15.35, t)
            pulse = 0.85 + 0.15 * math.sin(t * 3.8)
            tf = self.tilak_flares[self.theme_idx]
            self._blit_scaled_additive(
                target,
                tf,
                int(self.tx - tf.get_width() // 2),
                int(self.ty - tf.get_height() // 2),
                0.38 * ignite * pulse,
            )

            for t_ring, col_key in ((14.45, "gold"), (17.60, "gold")):
                if t_ring <= t <= t_ring + 1.65:
                    pr = clamp01((t - t_ring) / 1.65)
                    rc = tuple(int(c * (1.0 - pr) * 0.65) for c in th[col_key])  # type: ignore[arg-type]
                    rad_r = max(4, int(pr * self.w * 0.72))
                    pygame.draw.circle(target, rc, (int(self.tx), int(self.ty)), rad_r, max(1, int(1.6 * self.scale)))

        if dx_shake or dy_shake:
            surf.fill(BG_CHARCOAL)
            surf.blit(target, (dx_shake, dy_shake))

        # Safe-Zone Typography (above raised Talwar & cleanly below rear hooves)
        if t >= 6.40:
            ta = smoothstep(6.40, 7.40, t)
            self._blit_scaled_additive(surf, self.top_banners[self.theme_idx], 0, int(self.h * 0.045), ta)

        if t >= 16.20:
            tag_a = smoothstep(16.20, 17.20, t)
            self._blit_scaled_additive(surf, self.tag_banners[self.theme_idx], 0, int(self.h * 0.795), tag_a)

        if t >= 17.60:
            ca = smoothstep(17.60, 18.60, t)
            self._blit_scaled_additive(surf, self.climax_banners[self.theme_idx], 0, int(self.h * 0.865), ca)

    def render_frame(self, surf: pygame.Surface, t: float) -> None:
        """Render timeline frame at timestamp t (in seconds)."""
        t = t % DURATION
        if 0.95 <= t < 5.00:
            self._render_ide_scene(surf, t)
        elif 5.00 <= t < 5.48:
            self._render_sketch_scene(surf, t)
            ide_copy = pygame.Surface((self.w, self.h))
            self._render_ide_scene(ide_copy, t)
            surf.blit(ide_copy, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        else:
            self._render_sketch_scene(surf, t)


def run_snapshots(out_dir: Path) -> None:
    """Render 5 keyframe PNGs + horizontal contact sheet in headless mode."""
    os.environ["SDL_VIDEODRIVER"] = "dummy"
    pygame.init()
    pygame.display.set_mode((1, 1))

    out_dir.mkdir(parents=True, exist_ok=True)
    engine = ShivajiSketchEngine(DEFAULT_W, DEFAULT_H, REF_PATH, COLOR_REF_PATH)
    surf = pygame.Surface((DEFAULT_W, DEFAULT_H))

    timestamps = [0.45, 4.75, 9.80, 16.20, 20.50]
    thumbs: list[Image.Image] = []
    timings_ms: list[float] = []

    for ts in timestamps:
        t0 = time.perf_counter()
        engine.render_frame(surf, ts)
        elapsed_ms = (time.perf_counter() - t0) * 1000.0
        timings_ms.append(elapsed_ms)

        out_file = out_dir / f"frame_{ts:.2f}s.png"
        pygame.image.save(surf, str(out_file))
        with Image.open(out_file) as im:
            thumbs.append(im.convert("RGB").resize((270, 480), Image.Resampling.LANCZOS))
        print(f"Snapshot t={ts:5.2f}s -> {out_file.name} ({elapsed_ms:.2f} ms)")

    sheet = Image.new("RGB", (270 * len(thumbs), 480), (0, 0, 0))
    for i, th in enumerate(thumbs):
        sheet.paste(th, (i * 270, 0))
    sheet_path = out_dir / "contact_sheet.png"
    sheet.save(sheet_path, "PNG")
    print(f"Contact sheet saved: {sheet_path}")
    print(f"Avg frame render: {sum(timings_ms) / len(timings_ms):.2f} ms (max {max(timings_ms):.2f} ms)")
    pygame.quit()


def run_preview() -> None:
    """Launch live interactive desktop preview window centered on screen."""
    os.environ["SDL_VIDEO_CENTERED"] = "1"
    pygame.init()
    pygame.display.set_caption("Chhatrapati Shivaji Maharaj — Sketch to Color (C: Theme | R: Replay | Space: Pause | Esc: Quit)")
    screen = pygame.display.set_mode((DEFAULT_W, DEFAULT_H))
    engine = ShivajiSketchEngine(DEFAULT_W, DEFAULT_H, REF_PATH, COLOR_REF_PATH)
    clock = pygame.time.Clock()

    elapsed = 0.0
    paused = False
    running = True

    while running:
        dt = clock.tick(TARGET_FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_ESCAPE, pygame.K_q):
                    running = False
                elif event.key == pygame.K_SPACE:
                    paused = not paused
                elif event.key == pygame.K_r:
                    elapsed = 0.0
                    paused = False
                elif event.key == pygame.K_c:
                    engine.cycle_theme()

        if not paused:
            elapsed = (elapsed + dt) % DURATION

        engine.render_frame(screen, elapsed)
        pygame.display.flip()

    pygame.quit()


def main() -> None:
    parser = argparse.ArgumentParser(description="Chhatrapati Shivaji Maharaj — Ink Sketch to Royal Color Fill")
    parser.add_argument("--snapshot", type=Path, default=None, help="Render keyframe snapshots and exit.")
    args = parser.parse_args()

    if args.snapshot is not None:
        run_snapshots(args.snapshot)
    else:
        run_preview()


if __name__ == "__main__":
    main()

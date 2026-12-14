"""Chhatrapati Shivaji Maharaj — Veera Skanda 2K Reel Exporter & Cover Generator.

Exports a crisp 1440x2560 @ 60 FPS H.264 High MP4 (25.50s total:
0.00-21.80s sketch-to-color + beat drop showcase, 21.80-25.50s opaque
Tools-Behind-This-Reel outro card) and a unified Instagram Grid-Safe Cover.

CLI Usage:
    python reel_export.py --cover D:\\python\\reel_covers\\10_shivaji_maharaj_cover.png --check-dir ./check
    python reel_export.py --export D:\\python\\shivaji_maharaj_sketch\\shivaji_maharaj_2k.mp4
"""

from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import numpy as np
import pygame
from PIL import Image, ImageDraw, ImageFilter

import shivaji_maharaj_sketch as sm

W, H = 1440, 2560
FPS = 60

OUTRO_START = 21.80
OUTRO_FULL = 22.40
TOTAL_SEC = 25.50
TOTAL_FRAMES = int(round(TOTAL_SEC * FPS))

FONT_BOLD = r"C:\Windows\Fonts\segoeuib.ttf"
FONT_REG = r"C:\Windows\Fonts\segoeui.ttf"


def _find_ffmpeg() -> str:
    """Locate ffmpeg executable from imageio_ffmpeg, PATH, or sibling venvs."""
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe and Path(exe).exists():
            return exe
    except Exception:
        pass

    which_exe = shutil.which("ffmpeg")
    if which_exe:
        return which_exe

    root = Path(__file__).resolve().parent.parent
    candidates = sorted(
        root.glob("*/.venv/Lib/site-packages/imageio_ffmpeg/binaries/ffmpeg*.exe")
    )
    if candidates:
        return str(candidates[0])

    raise FileNotFoundError(
        "FFmpeg binary not found via imageio_ffmpeg, PATH, or sibling .venv."
    )


def _pil_to_rgb_surface(img: Image.Image) -> pygame.Surface:
    """Convert any PIL Image cleanly into a 24-bit opaque RGB Pygame Surface."""
    rgb = img.convert("RGB")
    return pygame.image.frombytes(rgb.tobytes(), rgb.size, "RGB")


def _surface_to_pil(surf: pygame.Surface) -> Image.Image:
    """Extract a PIL RGB Image from a Pygame Surface without .convert()."""
    raw = pygame.image.tobytes(surf, "RGB")
    return Image.frombytes("RGB", surf.get_size(), raw)


def _center_text(
    draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    text: str,
    font,
    fill: tuple[int, ...],
) -> None:
    """Draw horizontally and vertically centered text at (cx, cy)."""
    bbox = draw.textbbox((0, 0), text, font=font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw * 0.5 - bbox[0], cy - th * 0.5 - bbox[1]), text, font=font, fill=fill)


class SwarajyaOutroCard:
    """Pre-rendered opaque 24-bit 'Tools Behind This Reel' outro card for 2K video."""

    ROWS = [
        ("Engine", "Python 3.15 + Pygame-CE", (120, 210, 255)),
        ("Ink Trace", "1,273 Vector Polylines", (248, 224, 165)),
        ("Color Wash", "Chiaroscuro Paint Sweep", (255, 138, 36)),
        ("Beat FX", "Veera Skanda 14.4s Drop", (255, 200, 92)),
        ("2K Video", "1440 x 2560 @ 60 FPS", (130, 225, 175)),
        ("Source", "GitHub + Free Tutorial", (210, 175, 255)),
    ]

    def __init__(self) -> None:
        self.backdrop_surf: pygame.Surface | None = None
        self.card_surf: pygame.Surface | None = None

    def capture_backdrop(self, frozen_surf: pygame.Surface) -> None:
        """Capture frozen t=21.80s frame and bake the complete settled outro frame."""
        self.backdrop_surf = frozen_surf.copy()

        base = _surface_to_pil(frozen_surf).convert("RGBA")
        # Dim warhorse painting gracefully behind the glass card
        dimmed = Image.new("RGBA", (W, H), (8, 9, 14, 176))
        comp = Image.alpha_composite(base, dimmed)

        overlay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw = ImageDraw.Draw(overlay)

        # Card geometry matching dark editorial aesthetic inside safe reel bounds
        cx1, cy1, cx2, cy2 = 96, 470, 1344, 2090
        draw.rounded_rectangle(
            (cx1, cy1, cx2, cy2),
            radius=54,
            fill=(14, 15, 26, 232),
            outline=(210, 135, 50, 225),
            width=3,
        )
        draw.rounded_rectangle(
            (cx1 + 10, cy1 + 10, cx2 - 10, cy2 - 10),
            radius=46,
            outline=(255, 195, 110, 36),
            width=2,
        )

        f_pill = sm.load_pil_font(sm.FONT_CONSOLAB, 26)
        f_title = sm.load_pil_font(FONT_BOLD, 66)
        f_sub = sm.load_pil_font(sm.FONT_GEORGIAI, 34)
        f_key = sm.load_pil_font(sm.FONT_CONSOLAB, 30)
        f_val = sm.load_pil_font(FONT_BOLD, 34)
        f_cta = sm.load_pil_font(FONT_BOLD, 32)
        f_handle = sm.load_pil_font(sm.FONT_CONSOLAB, 32)

        # Top pill
        pw, ph = 520, 58
        px1 = (W - pw) // 2
        py1 = cy1 + 66
        draw.rounded_rectangle(
            (px1, py1, px1 + pw, py1 + ph),
            radius=29,
            fill=(32, 22, 16, 235),
            outline=(255, 145, 48, 210),
            width=2,
        )
        _center_text(draw, W * 0.5, py1 + ph * 0.5, "TOOLS BEHIND THIS REEL", f_pill, (255, 200, 120, 255))

        # Header
        _center_text(draw, W * 0.5, cy1 + 196, "Built With Python", f_title, (252, 246, 235, 255))
        _center_text(
            draw,
            W * 0.5,
            cy1 + 266,
            "Chhatrapati Shivaji Maharaj · Veera Skanda Edition",
            f_sub,
            (225, 196, 152, 230),
        )

        # Tool rows
        rx1, rx2 = cx1 + 64, cx2 - 64
        row_y = cy1 + 350
        row_h = 140
        row_gap = 20
        for label, value, accent in self.ROWS:
            draw.rounded_rectangle(
                (rx1, row_y, rx2, row_y + row_h),
                radius=26,
                fill=(22, 24, 39, 235),
                outline=(accent[0], accent[1], accent[2], 88),
                width=2,
            )
            # Accent indicator bar
            draw.rounded_rectangle(
                (rx1 + 24, row_y + 34, rx1 + 34, row_y + row_h - 34),
                radius=5,
                fill=(accent[0], accent[1], accent[2], 245),
            )
            draw.text((rx1 + 58, row_y + 49), label.upper(), font=f_key, fill=(accent[0], accent[1], accent[2], 240))

            vbbox = draw.textbbox((0, 0), value, font=f_val)
            vw = vbbox[2] - vbbox[0]
            vh = vbbox[3] - vbbox[1]
            draw.text(
                (rx2 - 42 - vw - vbbox[0], row_y + (row_h - vh) * 0.5 - vbbox[1]),
                value,
                font=f_val,
                fill=(246, 244, 240, 255),
            )
            row_y += row_h + row_gap

        # Bottom CTA pill
        cw, ch = 1040, 88
        cta_x1 = (W - cw) // 2
        cta_y1 = cy2 - 220
        draw.rounded_rectangle(
            (cta_x1, cta_y1, cta_x1 + cw, cta_y1 + ch),
            radius=44,
            fill=(42, 25, 14, 245),
            outline=(255, 166, 62, 240),
            width=3,
        )
        _center_text(
            draw,
            W * 0.5,
            cta_y1 + ch * 0.5,
            'Comment "SHIVRAY" for Free Code  ·  Save & Share',
            f_cta,
            (255, 228, 168, 255),
        )

        # Creator handle
        _center_text(draw, W * 0.5, cy2 - 72, "@shubham_bramhane16", f_handle, (175, 186, 208, 235))

        settled = Image.alpha_composite(comp, overlay)
        self.card_surf = _pil_to_rgb_surface(settled)

    def render(self, surf: pygame.Surface, cur_t: float) -> None:
        """Render smooth outro fade-in over frozen final artwork (pure 24-bit ops)."""
        assert self.backdrop_surf is not None and self.card_surf is not None
        u = sm.clamp01((cur_t - OUTRO_START) / max(1e-6, OUTRO_FULL - OUTRO_START))
        eased = sm.ease_out_cubic(u)
        alpha = int(round(eased * 255))

        if alpha >= 254:
            self.card_surf.set_alpha(None)
            surf.blit(self.card_surf, (0, 0))
        else:
            surf.blit(self.backdrop_surf, (0, 0))
            self.card_surf.set_alpha(alpha)
            surf.blit(self.card_surf, (0, 0))
            self.card_surf.set_alpha(None)


def generate_cover(
    out_path: Path,
    engine: sm.ShivajiSketchEngine,
    check_dir: Path | None = None,
) -> None:
    """Generate unified 1440x2560 dark grid-safe cover matching 01..09 portfolio style."""
    canvas = Image.new("RGBA", (W, H), (8, 9, 15, 255))

    # Subtle Bhagwa-gold radial studio glow behind the dark card
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    gdraw.ellipse((140, 520, 1300, 1980), fill=(175, 82, 24, 34))
    glow = glow.filter(ImageFilter.GaussianBlur(130))
    canvas = Image.alpha_composite(canvas, glow)

    draw = ImageDraw.Draw(canvas)

    # Grid-safe centered rounded card: fits cleanly inside 4:5 (380..2180)
    cx1, cy1, cx2, cy2 = 64, 405, 1376, 2115
    draw.rounded_rectangle(
        (cx1, cy1, cx2, cy2),
        radius=58,
        fill=(13, 14, 24, 248),
        outline=(195, 118, 42, 225),
        width=3,
    )
    draw.rounded_rectangle(
        (cx1 + 10, cy1 + 10, cx2 - 10, cy2 - 10),
        radius=50,
        outline=(255, 198, 120, 28),
        width=2,
    )

    f_pill = sm.load_pil_font(sm.FONT_CONSOLAB, 24)
    f_title = sm.load_pil_font(sm.FONT_GEORGIAB, 94)
    f_sub = sm.load_pil_font(sm.FONT_GEORGIAI, 42)
    f_cta = sm.load_pil_font(FONT_BOLD, 32)
    f_handle = sm.load_pil_font(sm.FONT_CONSOLAB, 32)

    # Top pill (inside 4:5 safe area)
    pw, ph = 520, 56
    px1 = (W - pw) // 2
    py1 = 468
    draw.rounded_rectangle(
        (px1, py1, px1 + pw, py1 + ph),
        radius=28,
        fill=(28, 20, 18, 245),
        outline=(235, 136, 48, 195),
        width=2,
    )
    _center_text(draw, W * 0.5, py1 + ph * 0.5, "●  PYTHON · LIVE INK SKETCH", f_pill, (255, 194, 108, 255))

    # Hero title & italic subtitle (inside 1:1 square y=560..2000 as well)
    _center_text(draw, W * 0.5, 634, "Jai Shivray", f_title, (254, 247, 232, 255))
    _center_text(
        draw,
        W * 0.5,
        728,
        "Live Sketch & Color Wash in Python",
        f_sub,
        (228, 188, 132, 238),
    )

    # Prepare full-warhorse unclipped 820x820 hero thumbnail with radial vignette
    full_art = _surface_to_pil(engine.painted_full_surf)
    crop_art = full_art.crop((80, 460, 1360, 2140))  # 1280 x 1680
    sq_size = max(crop_art.size)
    sq_bg = Image.new("RGB", (sq_size, sq_size), (11, 12, 21))
    sq_bg.paste(crop_art, ((sq_size - crop_art.width) // 2, (sq_size - crop_art.height) // 2))
    hero_sz = 820
    hero_rgb = sq_bg.resize((hero_sz, hero_sz), Image.Resampling.LANCZOS).convert("RGBA")

    # Smooth elliptical fade so hero melts cleanly into dark card
    yy, xx = np.mgrid[0:hero_sz, 0:hero_sz].astype(np.float32)
    nx = (xx - hero_sz * 0.5) / (hero_sz * 0.49)
    ny = (yy - hero_sz * 0.5) / (hero_sz * 0.49)
    rr = np.sqrt(nx * nx + ny * ny)
    alpha_mask = np.clip((1.02 - rr) / 0.24, 0.0, 1.0)
    alpha_mask = (alpha_mask * alpha_mask * (3.0 - 2.0 * alpha_mask) * 255.0).astype(np.uint8)
    hero_rgb.putalpha(Image.fromarray(alpha_mask, mode="L"))

    # Subtle framing glow behind hero artwork
    hero_glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    hgdraw = ImageDraw.Draw(hero_glow)
    hx1 = (W - hero_sz) // 2
    hy1 = 804
    hgdraw.ellipse((hx1 + 40, hy1 + 40, hx1 + hero_sz - 40, hy1 + hero_sz - 40), fill=(255, 118, 28, 38))
    hero_glow = hero_glow.filter(ImageFilter.GaussianBlur(70))
    canvas = Image.alpha_composite(canvas, hero_glow)

    canvas.alpha_composite(hero_rgb, (hx1, hy1))
    draw = ImageDraw.Draw(canvas)

    # Bottom golden-bordered CTA pill (inside 1:1 safe bounds)
    cw, ch = 840, 82
    cta_x1 = (W - cw) // 2
    cta_y1 = 1715
    draw.rounded_rectangle(
        (cta_x1, cta_y1, cta_x1 + cw, cta_y1 + ch),
        radius=41,
        fill=(34, 22, 16, 245),
        outline=(240, 160, 62, 235),
        width=3,
    )
    _center_text(
        draw,
        W * 0.5,
        cta_y1 + ch * 0.5,
        'Comment "SHIVRAY" · Python Source',
        f_cta,
        (255, 224, 158, 255),
    )

    # Handle inside 1:1 & 4:5 bottom band
    _center_text(draw, W * 0.5, 1878, "@shubham_bramhane16", f_handle, (175, 184, 206, 238))

    out_path.parent.mkdir(parents=True, exist_ok=True)
    final_rgb = canvas.convert("RGB")
    final_rgb.save(out_path, "PNG", optimize=True)
    print(f"Saved cover: {out_path} ({final_rgb.size[0]}x{final_rgb.size[1]})")

    if check_dir is not None:
        check_dir.mkdir(parents=True, exist_ok=True)
        grid_chk = final_rgb.copy()
        g = ImageDraw.Draw(grid_chk)
        # 4:5 profile grid box (y=380..2180)
        g.rectangle((2, 380, W - 3, 2180), outline=(255, 215, 0), width=6)
        # 1:1 square center box (y=560..2000)
        g.rectangle((8, 560, W - 9, 2000), outline=(0, 225, 255), width=6)
        grid_out = check_dir / "cover_grid_check.png"
        grid_chk.save(grid_out, "PNG")
        print(f"Saved cover grid check: {grid_out}")


def run_check(check_dir: Path, engine: sm.ShivajiSketchEngine) -> None:
    """Render key 2K verification frames (strokes, wash, outro) to check_dir."""
    check_dir.mkdir(parents=True, exist_ok=True)
    surf = pygame.Surface((W, H))
    outro = SwarajyaOutroCard()

    # Capture frozen frame at OUTRO_START first
    engine.render_frame(surf, OUTRO_START)
    outro.capture_backdrop(surf)

    samples = [
        ("frame_2k_4.75s_head.png", 4.75),
        ("frame_2k_9.80s_sketch.png", 9.80),
        ("frame_2k_16.20s_wash.png", 16.20),
        ("frame_2k_24.20s_outro.png", 24.20),
    ]
    for name, cur_t in samples:
        t0 = time.perf_counter()
        if cur_t < OUTRO_START:
            engine.render_frame(surf, cur_t)
        else:
            outro.render(surf, cur_t)
        dt_ms = (time.perf_counter() - t0) * 1000.0
        out_file = check_dir / name
        _surface_to_pil(surf).save(out_file, "PNG")
        print(f"Saved 2K check frame {name} (t={cur_t:.2f}s, {dt_ms:.1f} ms)")


def export_mp4(out_path: Path, engine: sm.ShivajiSketchEngine) -> None:
    """Pipe 1,530 native 1440x2560 @ 60 FPS RGB frames straight into FFmpeg H.264 High."""
    ffmpeg_exe = _find_ffmpeg()
    out_path.parent.mkdir(parents=True, exist_ok=True)

    cmd = [
        ffmpeg_exe,
        "-y",
        "-f",
        "rawvideo",
        "-vcodec",
        "rawvideo",
        "-s",
        f"{W}x{H}",
        "-pix_fmt",
        "rgb24",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-c:v",
        "libx264",
        "-preset",
        "medium",
        "-crf",
        "17",
        "-profile:v",
        "high",
        "-level",
        "4.2",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out_path),
    ]

    print(f"Exporting {TOTAL_FRAMES} frames ({TOTAL_SEC:.2f}s @ {FPS} FPS, {W}x{H}) -> {out_path}")
    print(f"Using FFmpeg: {ffmpeg_exe}")

    surf = pygame.Surface((W, H))
    outro = SwarajyaOutroCard()
    t_start = time.perf_counter()

    proc = subprocess.Popen(
        cmd,
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    assert proc.stdin is not None

    try:
        for idx in range(TOTAL_FRAMES):
            cur_t = idx / float(FPS)
            if cur_t < OUTRO_START:
                engine.render_frame(surf, cur_t)
            else:
                if outro.card_surf is None:
                    engine.render_frame(surf, OUTRO_START)
                    outro.capture_backdrop(surf)
                outro.render(surf, cur_t)

            proc.stdin.write(pygame.image.tobytes(surf, "RGB"))

            if (idx + 1) % 180 == 0 or idx + 1 == TOTAL_FRAMES:
                elapsed = time.perf_counter() - t_start
                pct = 100.0 * (idx + 1) / TOTAL_FRAMES
                fps_eff = (idx + 1) / max(1e-6, elapsed)
                print(
                    f"  Progress: {idx + 1}/{TOTAL_FRAMES} ({pct:5.1f}%) | "
                    f"{elapsed:5.1f}s elapsed | {fps_eff:4.1f} frames/s"
                )
    finally:
        proc.stdin.close()

    stderr_bytes = proc.stderr.read() if proc.stderr is not None else b""
    ret = proc.wait()
    if ret != 0:
        raise RuntimeError(f"FFmpeg exited with code {ret}:\n{stderr_bytes.decode(errors='replace')}")

    total_elapsed = time.perf_counter() - t_start
    size_mb = out_path.stat().st_size / (1024 * 1024)
    print(f"Export complete in {total_elapsed:.1f}s -> {out_path} ({size_mb:.2f} MB)")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Veera Skanda 2K Reel Exporter & Instagram Cover Generator"
    )
    parser.add_argument("--cover", type=Path, help="Output PNG path for 1440x2560 cover")
    parser.add_argument("--check-dir", type=Path, help="Directory for grid check & 2K sample PNGs")
    parser.add_argument("--export", type=Path, help="Output MP4 path for 1440x2560 @ 60 FPS video")
    args = parser.parse_args()

    if not any([args.cover, args.check_dir, args.export]):
        parser.print_help()
        sys.exit(1)

    pygame.init()
    engine = sm.ShivajiSketchEngine(width=W, height=H)
    print(
        f"Loaded ShivajiSketchEngine @ {W}x{H} ({len(engine.strokes)} strokes)"
    )

    if args.cover:
        generate_cover(args.cover, engine, check_dir=args.check_dir)
    if args.check_dir:
        run_check(args.check_dir, engine)
    if args.export:
        export_mp4(args.export, engine)

    pygame.quit()


if __name__ == "__main__":
    main()

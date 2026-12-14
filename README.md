# Chhatrapati Shivaji Maharaj — Veera Skanda

> Live charcoal ink vector sketch (`1,273` strokes) -> fiery Bhagwa paint-wash & battle embers in Python.

![Python](https://img.shields.io/badge/Python-3.15-3776AB?style=flat-square&logo=python&logoColor=white)
![Pygame-CE](https://img.shields.io/badge/Pygame--CE-2.5.8-00D4FF?style=flat-square)
[![Instagram](https://img.shields.io/badge/Instagram-%40shubham__bramhane16-E4405F?style=flat-square&logo=instagram&logoColor=white)](https://www.instagram.com/shubham_bramhane16/)

---

## Highlights

- **Vector Ink Extraction:** Traces `1,273` continuous charcoal polylines from [shivaji_ref.png](./shivaji_ref.png), animating a live glowing stylus across the rearing warhorse, Bhavani Talwar, and royal silhouette (`0.0s – 14.4s`).
- **Veera Skanda Drop & Bhagwa Wash:** Timed to the `14.4s` beat drop with a damped impact shake, `75` rising Bhagwa ember sparks, and a radial chiaroscuro color reveal painted from [shivaji_color_ref.png](./shivaji_color_ref.png) (`14.4s – 21.8s`).
- **2K 60 FPS Exporter & Grid-Safe Cover:** Exports native `1440x2560 @ 60 FPS` H.264 High MP4 with an opaque **Tools Behind This Reel** outro card (`21.8s – 25.5s`) and a unified dark Instagram profile cover via [reel_export.py](./reel_export.py).

---

## Tech Stack

- **Python 3.15** · **Pygame-CE 2.5.8** · **NumPy** · **Pillow (PIL)** · **FFmpeg (`libx264`)**

## Quick Start

```bash
git clone https://github.com/shubham-bramhane/shivaji_maharaj_sketch.git
cd shivaji_maharaj_sketch
pip install pygame-ce numpy pillow
```

### Run Live Preview

```bash
python shivaji_maharaj_sketch.py
```

### Export Video *(Optional)*

```bash
python reel_export.py --cover 10_shivaji_maharaj_cover.png
python reel_export.py --export shivaji_maharaj_2k.mp4
```

---

## Keyboard Controls

| Key | Action |
| --- | --- |
| `C` | Cycle visual ink theme |
| `Space` | Pause / Resume animation |
| `R` | Restart timeline from `0.0s` |
| `Esc` / `Q` | Quit live preview |

## Project Files

| File | Purpose |
| --- | --- |
| `shivaji_maharaj_sketch.py` | Main animation engine (`1,273` strokes, Bhagwa ember physics, `--snapshot` support) |
| `reel_export.py` | `1440x2560 @ 60 FPS` H.264 MP4 exporter, outro card & Instagram cover generator |
| `shivaji_ref.png` | Monochrome charcoal reference illustration for stroke vectorization |
| `shivaji_color_ref.png` | Pixel-aligned chiaroscuro color painting for the `14.4s` wash reveal |

---

## Connect

Built by **Shubham Bramhane** — follow **[@shubham_bramhane16](https://www.instagram.com/shubham_bramhane16/)** on Instagram for more Python creative coding & 3D particle reels.

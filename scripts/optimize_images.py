#!/usr/bin/env python3
"""Local-only image optimizer: generates responsive WebP variants and manifest.json."""
from __future__ import annotations

import json
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src" / "images"
OUT_DIR = ROOT / "assets" / "img"
HERO_SRC = ROOT / "assets" / "hero-blue.jpg"
MAX_BYTES = 150 * 1024


def save_webp_capped(im: Image.Image, target_w: int, out_path: Path, init_q: int = 78) -> tuple[int, int]:
    """Resize preserving aspect ratio and save as WebP within MAX_BYTES."""
    w, h = im.size
    target_h = max(1, round(h * (target_w / w)))
    resized = im.resize((target_w, target_h), Image.LANCZOS)
    for q in (init_q, 70, 60):
        resized.save(out_path, "WEBP", quality=q, method=6)
        if out_path.stat().st_size <= MAX_BYTES:
            break
    size_kb = out_path.stat().st_size / 1024
    print(f"  {out_path.name:36s} {target_w}x{target_h}  {size_kb:6.1f} KB")
    return target_w, target_h


def main() -> int:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest: dict[str, dict] = {}

    if HERO_SRC.exists():
        hero_im = Image.open(HERO_SRC).convert("RGB")
        w1600, h1600 = save_webp_capped(hero_im, 1600, OUT_DIR / "hero-1600.webp", init_q=80)
        w900, h900 = save_webp_capped(hero_im, 900, OUT_DIR / "hero-900.webp", init_q=78)
        manifest["hero"] = {"w1600": w1600, "h1600": h1600, "w900": w900, "h900": h900}

    if SRC_DIR.exists():
        for p in sorted(SRC_DIR.iterdir()):
            if p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp"}:
                continue
            stem = p.stem
            im = Image.open(p).convert("RGB")
            w600, h600 = save_webp_capped(im, 600, OUT_DIR / f"{stem}-600.webp", init_q=78)
            w1200, h1200 = save_webp_capped(im, 1200, OUT_DIR / f"{stem}-1200.webp", init_q=78)
            manifest[stem] = {"w600": w600, "h600": h600, "w1200": w1200, "h1200": h1200}

    (OUT_DIR / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(manifest)} entries to assets/img/manifest.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

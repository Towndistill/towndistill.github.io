#!/usr/bin/env python3
"""Enforce TownDistill v4 strict loading performance budgets (stdlib only)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

BUDGET_FIRST_LOAD = 450 * 1024
BUDGET_IMG = 150 * 1024
BUDGET_JS = 22 * 1024
BUDGET_CSS = 80 * 1024


def main() -> int:
    failed = False
    first_load_files = [
        ROOT / "index.html",
        ROOT / "assets" / "styles.css",
        ROOT / "assets" / "site.js",
        ROOT / "assets" / "img" / "hero-1600.webp",
    ]

    print("=== TownDistill Performance Budget Check ===")
    first_total = 0
    for f in first_load_files:
        if not f.exists():
            print(f"[FAIL] Missing first-load asset: {f.relative_to(ROOT)}")
            failed = True
            continue
        sz = f.stat().st_size
        first_total += sz
        print(f"  first-load  {str(f.relative_to(ROOT)):32s} {sz / 1024:7.2f} KB")

    status = "OK" if first_total <= BUDGET_FIRST_LOAD else "FAIL"
    print(f"[{status}] Homepage first-load total: {first_total / 1024:.2f} KB / {BUDGET_FIRST_LOAD / 1024:.0f} KB")
    if first_total > BUDGET_FIRST_LOAD:
        failed = True

    css_sz = (ROOT / "assets" / "styles.css").stat().st_size
    js_sz = (ROOT / "assets" / "site.js").stat().st_size
    for label, sz, lim in [
        ("assets/styles.css", css_sz, BUDGET_CSS),
        ("assets/site.js", js_sz, BUDGET_JS),
    ]:
        ok = sz <= lim
        print(f"[{'OK' if ok else 'FAIL'}] {label:32s} {sz / 1024:7.2f} KB / {lim / 1024:.0f} KB")
        if not ok:
            failed = True

    img_dir = ROOT / "assets" / "img"
    over_imgs = []
    img_count = 0
    for p in sorted(img_dir.glob("*.webp")):
        img_count += 1
        sz = p.stat().st_size
        if sz > BUDGET_IMG:
            over_imgs.append((p.name, sz))
            failed = True
    print(f"[{'FAIL' if over_imgs else 'OK'}] WebP assets checked: {img_count} files (limit {BUDGET_IMG // 1024} KB each)")
    for name, sz in over_imgs:
        print(f"  [FAIL] {name}: {sz / 1024:.2f} KB > {BUDGET_IMG // 1024} KB")

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())

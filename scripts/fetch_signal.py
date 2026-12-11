#!/usr/bin/env python3
"""Fetch latest AI & tech titles/links from curated RSS/Atom feeds (stdlib only)."""
from __future__ import annotations

import datetime as dt
import email.utils
import gzip
import html
import json
import os
import re
import ssl
import subprocess
import sys
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONTENT = ROOT / "src" / "content"
FEEDS_PATH = CONTENT / "signal-feeds.json"
OUT_PATH = CONTENT / "signal.json"

USER_AGENT = "TownDistillSignal/1.0 (+https://towndistill.github.io)"
ATOM_NS = "{http://www.w3.org/2005/Atom}"
MAX_AGE_DAYS = 45
PER_SOURCE_LIMIT = 5
TOTAL_CAP = 80


def clean_title(raw: str) -> str:
    """Strip HTML/XML tags, unescape entities, and collapse whitespace."""
    no_tags = re.sub(r"<[^>]+>", "", raw or "")
    return re.sub(r"\s+", " ", html.unescape(no_tags)).strip()


def parse_date(raw: str) -> dt.datetime | None:
    """Parse RFC 2822 or ISO 8601 timestamps into timezone-aware UTC datetimes."""
    text = (raw or "").strip()
    if not text:
        return None
    try:
        parsed = email.utils.parsedate_to_datetime(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        pass
    try:
        iso = text.replace("Z", "+00:00")
        parsed = dt.datetime.fromisoformat(iso)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed.astimezone(dt.timezone.utc)
    except Exception:
        return None


def first_el(parent: ET.Element, *tags: str) -> ET.Element | None:
    """Return the first matching child element without relying on Element truthiness."""
    for tag in tags:
        el = parent.find(tag)
        if el is not None:
            return el
    return None


def parse_feed(xml_bytes: bytes, source_name: str, cutoff: dt.datetime) -> list[dict]:
    """Parse RSS 2.0 or Atom XML bytes into normalized signal item dicts."""
    root = ET.fromstring(xml_bytes)
    items: list[dict] = []

    # RSS 2.0
    channel = root.find("channel")
    if channel is not None or root.tag.endswith("rss"):
        parent = channel if channel is not None else root
        nodes = parent.findall("item")
        for node in nodes:
            title = clean_title(node.findtext("title") or "")
            link = (node.findtext("link") or "").strip()
            pub_raw = node.findtext("pubDate") or node.findtext("{http://purl.org/dc/elements/1.1/}date") or ""
            when = parse_date(pub_raw)
            if not title or not link or not when or when < cutoff:
                continue
            items.append({
                "title": title,
                "link": link,
                "source": source_name,
                "date": when.strftime("%Y-%m-%d"),
                "_iso": when.isoformat(),
            })
    else:
        # Atom
        entries = root.findall(f"{ATOM_NS}entry")
        if not entries:
            entries = root.findall("entry")
        for entry in entries:
            t_el = first_el(entry, f"{ATOM_NS}title", "title")
            title = clean_title("".join(t_el.itertext()) if t_el is not None else "")

            links = entry.findall(f"{ATOM_NS}link")
            if not links:
                links = entry.findall("link")
            href = ""
            for lk in links:
                rel = lk.attrib.get("rel", "alternate")
                cand = (lk.attrib.get("href") or "").strip()
                if cand and rel == "alternate":
                    href = cand
                    break
                if cand and not href:
                    href = cand

            p_el = first_el(entry, f"{ATOM_NS}published", f"{ATOM_NS}updated", "published", "updated")
            when = parse_date(p_el.text if p_el is not None and p_el.text else "")
            if not title or not href or not when or when < cutoff:
                continue
            items.append({
                "title": title,
                "link": href,
                "source": source_name,
                "date": when.strftime("%Y-%m-%d"),
                "_iso": when.isoformat(),
            })

    items.sort(key=lambda x: x["_iso"], reverse=True)
    return items[:PER_SOURCE_LIMIT]


def fetch_bytes(url: str) -> bytes:
    """Fetch URL bytes with strict TLS verification, supporting gzip and macOS CA fallback."""
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Encoding": "gzip"})
    raw = b""
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            raw = resp.read()
    except urllib.error.URLError as exc:
        if "CERTIFICATE_VERIFY_FAILED" in str(exc) and os.path.exists("/etc/ssl/cert.pem"):
            ctx = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
            with urllib.request.urlopen(req, timeout=15, context=ctx) as resp:
                raw = resp.read()
        elif "CERTIFICATE_VERIFY_FAILED" in str(exc):
            raw = subprocess.check_output(
                ["curl", "--compressed", "-fsSL", "-m", "15", "-A", USER_AGENT, url],
                timeout=18,
            )
        else:
            raise
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return raw.lstrip(b"\xef\xbb\xbf")


def main() -> int:
    feeds = json.loads(FEEDS_PATH.read_text(encoding="utf-8"))
    existing: list[dict] = []
    if OUT_PATH.exists():
        try:
            existing = json.loads(OUT_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = []

    now = dt.datetime.now(dt.timezone.utc)
    cutoff = now - dt.timedelta(days=MAX_AGE_DAYS)

    fetched: list[dict] = []
    ok_count = 0

    for feed in feeds:
        name = feed["name"]
        url = feed["url"]
        try:
            raw = fetch_bytes(url)
            parsed = parse_feed(raw, name, cutoff)
            ok_count += 1
            fetched.extend(parsed)
            print(f"[OK] {name}: {len(parsed)} recent items")
        except Exception as exc:
            print(f"[WARN] {name} ({url}): {exc}", file=sys.stderr)

    if ok_count == 0:
        print("[WARN] Zero feeds succeeded; keeping existing signal.json unchanged.", file=sys.stderr)
        return 0

    merged_by_link: dict[str, dict] = {}
    for item in existing + fetched:
        link = (item.get("link") or "").strip()
        if not link:
            continue
        iso = item.get("_iso") or item.get("iso") or f"{item.get('date', '1970-01-01')}T00:00:00+00:00"
        clean_item = {
            "title": item["title"],
            "link": link,
            "source": item["source"],
            "date": item["date"],
            "iso": iso,
        }
        prev = merged_by_link.get(link)
        if not prev or clean_item["iso"] >= prev["iso"]:
            merged_by_link[link] = clean_item

    merged = sorted(merged_by_link.values(), key=lambda x: (x["iso"], x["title"]), reverse=True)[:TOTAL_CAP]
    OUT_PATH.write_text(json.dumps(merged, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(merged)} signal items from {ok_count}/{len(feeds)} feeds.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

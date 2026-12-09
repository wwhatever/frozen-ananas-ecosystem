#!/usr/bin/env python3
"""Publish artwork uploaded as an actual image under uploads/.

Usage: python scripts/ingest_uploads.py
Only PNG and JPEG are accepted; images stay as native binary files.
"""
import json
import re
import shutil
import struct
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
INCOMING = ROOT / "uploads"
ARTWORKS = ROOT / "artworks"
CATALOG = ROOT / "gallery.json"
MIN_WIDTH = 1024
MIN_HEIGHT = 1024

def dimensions(path: Path):
    with path.open("rb") as f:
        head = f.read(32)
        if head[:8] == b"\x89PNG\r\n\x1a\n":
            return struct.unpack(">II", head[16:24])
        if head[:2] != b"\xff\xd8":
            raise ValueError("Unsupported image type; use PNG or JPEG")
        f.seek(2)
        while True:
            b = f.read(1)
            if not b:
                raise ValueError("Malformed JPEG")
            if b != b"\xff":
                continue
            marker = f.read(1)
            while marker == b"\xff":
                marker = f.read(1)
            if marker in [bytes([x]) for x in range(0xC0, 0xC4)] + [bytes([x]) for x in range(0xC5, 0xC8)] + [bytes([x]) for x in range(0xC9, 0xCC)] + [bytes([x]) for x in range(0xCD, 0xD0)]:
                length = int.from_bytes(f.read(2), "big")
                data = f.read(length - 2)
                return int.from_bytes(data[3:5], "big"), int.from_bytes(data[1:3], "big")
            if marker in (b"\xd8", b"\xd9") or (marker and 0xD0 <= marker[0] <= 0xD7):
                continue
            lengthbytes = f.read(2)
            if len(lengthbytes) < 2:
                raise ValueError("Malformed JPEG")
            length = int.from_bytes(lengthbytes, "big")
            if length < 2:
                raise ValueError("Malformed JPEG")
            f.seek(length - 2, 1)

def slugify(value):
    return re.sub(r"[^a-z0-9]+", "-", value.lower()).strip("-")

def main():
    data = json.loads(CATALOG.read_text(encoding="utf-8"))
    files = sorted(p for p in INCOMING.iterdir() if p.is_file() and p.suffix.lower() in {".png", ".jpg", ".jpeg"})
    if not files:
        print("No new image files in uploads/")
        return
    # Validate entire upload batch BEFORE making changes, to prevent partial publication.
    prepared = []
    for path in files:
        slug = slugify(path.stem)
        if not slug:
            raise ValueError(f"Invalid artwork filename: {path.name}")
        width, height = dimensions(path)
        if width < MIN_WIDTH or height < MIN_HEIGHT:
            raise ValueError(f"{path.name} is only {width} x {height}. Minimum {MIN_WIDTH} x {MIN_HEIGHT}. Never upscale a bad file.")
        output_id = f"fa-{datetime.now(timezone.utc):%Y%m%d}-{slug}"
        existing = next((w for w in data["works"] if w["id"].endswith("-" + slug) and w.get("status") == "draft"), None)
        if existing is not None:
            output_id = existing["id"]
        destination = ARTWORKS / output_id / ("master.png" if path.suffix.lower() == ".png" else "master.jpg")
        if destination.exists():
            raise ValueError(f"Artwork already exists: {destination}")
        prepared.append((path, slug, width, height, output_id, destination, existing))
    for path, slug, width, height, output_id, destination, existing in prepared:
        destination.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(path), str(destination))
        relative = destination.relative_to(ROOT).as_posix()
        when = datetime.now(timezone.utc).isoformat(timespec="seconds")
        if existing is None:
            title = slug.replace("-", " ").title()
            existing = {
                "id": output_id, "title": title, "status": "published", "demo": False,
                "created_at": when, "published_at": when, "image": relative,
                "alt": f"{title}, a digital experimental artwork.",
                "creator_type": "human-ai",
                "method": f"Original {width} x {height} image, uploaded without resizing.",
                "reflection": "A new work in the Frozen Ananas experimental gallery.",
                "provenance": {"image_model": "not recorded", "prompt_reference": "Upload from GitHub", "inspirations": []},
                "memory": {"experiment_question": "What comes next?", "novelty_notes": "Uploaded original; no resizing performed.", "next_questions": []},
                "curation": {"classification": "published experiment", "featured": True}
            }
            data["works"].insert(0, existing)
        else:
            existing["status"] = "published"
            existing["published_at"] = when
            existing["image"] = relative
            existing["method"] = f"Original {width} x {height} image; uploaded without resizing. " + existing.get("method", "")
            existing.setdefault("curation", {})["featured"] = True
            existing.setdefault("provenance", {})["note"] = f"Original {width} x {height} binary image, unresized, replaces withdrawn compressed preview."
        print(f"Published {existing['title']}: {width} x {height} -> {relative}")
    data["updated_at"] = datetime.now(timezone.utc).date().isoformat()
    CATALOG.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

if __name__ == "__main__":
    main()

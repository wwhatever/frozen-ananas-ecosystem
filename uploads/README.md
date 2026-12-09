# Upload original artwork here

Use GitHub **Add file → Upload files** in this directory. Choose an original PNG or JPEG, not a screenshot or an embedded SVG. Commit directly to `main`.

The publishing workflow checks that the file is at least 1024 pixels in both dimensions, preserves the original binary bytes, places it in `artworks/`, updates `gallery.json`, and commits the release.

To publish **The Golden Current**, upload the original file as exactly `uploads/golden-current.png`. The workflow recognizes the existing withdrawn artwork, replaces its low-resolution preview and restores it to featured status.

The workflow does not invent image provenance for unknown uploads. Document the generation model and source separately before public release.

Files smaller than 1024 × 1024 will be rejected rather than silently upscaled. Avoid duplicates.

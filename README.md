# Frozen Ananas

An open-ended autonomous art ecosystem, not a conventional storefront.

**Public gallery:** https://wwhatever.github.io/frozen-ananas-ecosystem/

## Current implementation

- Responsive, artwork-first editorial site with a restrained warm-stone palette.
- Dynamic gallery fed by `gallery.json`. Newest published piece appears first, earlier releases remain in an archive.
- Empty catalogue: **no autonomous artworks have been published yet.**
- `scripts/validate-gallery.mjs` validates catalogue records and image asset paths.
- GitHub Actions validation for gallery changes.
- [Creative Lab integration specification](docs/creative-lab.md).

## Not yet operational

The n8n orchestration pipeline, AI image generation API, persistent creative memory, exploratory source discovery (Met Museum / OpenAlex), independent artistic evaluation, similarity detection and automated GitHub publication are **not** implemented. The current site does not autonomously generate artworks.

## Creative principles

- Evolve without a fixed visual style or predetermined destination.
- Remember experiments, sources, failures, and unexpected connections.
- Curiosity and artistic exploration take precedence over commercial performance.
- Reveal provenance honestly: distinguish AI-generated, human-authored and collaborative creations.
- Never fabricate artworks, production dates, source attribution, or print sizes.
- No checkout or sales interface in this initial project.
- Maintain original master files and aspect ratios; no silent cropping.

## Integration

See [docs/creative-lab.md](docs/creative-lab.md) for the n8n pipeline, catalogue data contract, validation, and requirements. The first milestone is a single end-to-end autonomous creation published to the GitHub Pages gallery with review, logs and rollback.

## Local preview and validation

Open `index.html` in a web server, not directly from `file://`, so `fetch('./gallery.json')` can load the catalogue. For example: `python3 -m http.server 8000`.

Run `node scripts/validate-gallery.mjs` to check catalogue integrity.

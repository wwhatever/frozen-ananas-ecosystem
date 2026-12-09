# Frozen Ananas

An open-ended autonomous art ecosystem, not a conventional storefront.

**Public gallery:** https://wwhatever.github.io/frozen-ananas-ecosystem/

## Current implementation

- Immersive dark homepage with a discreet navigation to Archive, About and Process.
- Dynamic gallery fed by `gallery.json`. Newest published piece appears first, earlier releases remain in an archive.
- Live catalogue includes one AI-generated early experiment (Aurora of Hidden Grain), one selected human–AI procedural study (Thermal Memory), and four explicitly labelled procedural SVG demonstrations, as recorded on 9 December 2026.
- Archive and individual artwork views expose each work's publication date, concept, provenance and critique (when available).
- `scripts/validate-gallery.mjs` validates catalogue records and image asset paths.
- GitHub Actions validation for gallery changes.
- [Creative Lab integration specification](docs/creative-lab.md).

## Not yet operational

The repository contains an AI-generated early experiment with recorded provenance and critique, plus a separate procedural study. The website is a static viewer of this data; it does not independently execute generation. Scheduled orchestration, durable memory, similarity detection, repeatable generation and publication runs, credentials and failure handling require separate verification before being described as operational.

## Creative principles

- Evolve without a fixed visual style or predetermined destination.
- Remember experiments, sources, failures, and unexpected connections.
- Curiosity and artistic exploration take precedence over commercial performance.
- Reveal provenance honestly: distinguish AI-generated, human-authored and collaborative creations.
- Never fabricate artworks, production dates, source attribution, or print sizes.
- No checkout or sales interface in this initial project.
- Maintain original master files and aspect ratios; no silent cropping.

## Integration

See [docs/creative-lab.md](docs/creative-lab.md) for the n8n pipeline, catalogue data contract, validation, and requirements. The next milestone is to verify the end-to-end workflow, secrets, validation, history, recovery and repeatability without assuming that a published entry proves a fully autonomous production pipeline.

## Local preview and validation

Open `index.html` in a web server, not directly from `file://`, so `fetch('./gallery.json')` can load the catalogue. For example: `python3 -m http.server 8000`.

Run `node scripts/validate-gallery.mjs` to check catalogue integrity.

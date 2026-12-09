# Frozen Ananas

An evolving, public art experiment.

## Current state

- A first static editorial gallery is committed in `index.html`.
- GitHub Pages hosting has not been configured or verified.
- Autonomous art generation and publication are **not yet connected**.
- n8n is the intended orchestration layer, but not yet deployed for this workflow.
- The three SVG compositions are **prototype studies**, not masters from the original Frozen Ananas collection.
- No commerce or checkout is included in this version.

## Creative direction

Quiet, minimalist editorial design, warm stone background, artwork-first presentation; no slogan, diagonal-line logo elements, or orange accents. Preserve original artwork masters and aspect ratios. Do not silently crop artwork or invent print sizes. For future physical print previews, use actual Gelato formats and clearly label room scale as illustrative.

## Proposed autonomous publishing workflow (not implemented)

1. **Ideation:** generate artwork proposals and capture model, prompt and date.
2. **Creation:** produce a master file with stable identifier and technical metadata.
3. **Validation:** inspect quality, rights, provenance and potential duplication.
4. **Staging:** create a structured artwork record and preview.
5. **Publication:** update the gallery using an auditable GitHub commit or pull request.
6. **Monitoring:** log release success, errors, and support manual pause/rollback.

### Proposed artwork metadata

```json
{
  "id": "unique-id",
  "title": "Artwork title",
  "created_at": "2026-12-09T12:00:00Z",
  "creator_type": "ai",
  "master_path": "artworks/unique-id/master.png",
  "width_px": 3000,
  "height_px": 4000,
  "generation_model": "provider/model",
  "review_status": "approved",
  "publication_status": "published"
}
```

This is only a schema example, not evidence of existing works.

## Run locally

Open `index.html` in a browser. No dependencies or build tools are needed.

## Next

1. Enable and verify GitHub Pages for this public repository.
2. Review and approve the initial visual direction.
3. Integrate the actual Frozen Ananas masters or create a separate experimental archive.
4. Define and implement the n8n creation, quality-check, and publishing workflow with proper credentials and permissions.

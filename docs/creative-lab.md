# Creative Lab → gallery publishing

The website reads `gallery.json` and displays only entries where `status` is `published`. The latest publication appears first and older experiments form an archive. As of 9 December 2026 the catalogue contains one AI-generated published work and four clearly identified demonstration works. This static website can display those records, but does not independently create or publish new works.

## Format of a published work

Each work must have a unique lowercase slug ID, title, ISO-8601 creation and publication dates, relative image path, creator type, method, reflection and provenance object.

```json
{
  "id": "experiment-0001",
  "title": "A title created by the system",
  "status": "published",
  "created_at": "2026-12-09T15:00:00Z",
  "published_at": "2026-12-09T16:00:00Z",
  "image": "artworks/experiment-0001/master.png",
  "alt": "Accessible description of the image",
  "creator_type": "ai",
  "method": "Digital generative artwork",
  "reflection": "A short poetic observation.",
  "provenance": {
    "image_model": "provider/model-version",
    "prompt_reference": "stored-prompt-identifier",
    "inspirations": []
  },
  "memory": {
    "experiment_question": "What is being explored?",
    "novelty_notes": "How is it different?",
    "next_questions": ["What emerges next?"]
  }
}
```

This is a format example **only**, not a published artwork.

## Proposed / to-be-verified publishing pipeline

1. Scheduled trigger with adjustable cadence.
2. Discover public inspiration via Metropolitan Museum of Art API and OpenAlex; verify usage rights and record sources.
3. Consult memory (past published works, failed experiments, artistic questions).
4. Form an exploratory creative concept without an enforced house style.
5. Generate candidate images using an authorized image generation API.
6. Run critique, safety, licensing, similarity and duplicate checks; limit retries.
7. Save the original master and metadata to durable storage.
8. Submit the image and updated catalogue to GitHub in a controlled commit or pull request.
9. Confirm publication, log failures, and update creative memory.

## Publication safety

- Never commit API keys or personal tokens to GitHub.
- Preserve existing works and original image files.
- Check licence and provenance of inspiration sources.
- Use a cost ceiling, a pause mechanism and a maximum number of attempts per run.
- Validate locally with `node scripts/validate-gallery.mjs` before committing.
- The GitHub Actions validator checks catalogue structure and referenced local files. It does **not** validate artistic merit, image originality, copyright or content safety.

## Next integration requirement

Configure n8n, persistent memory storage, an image generation provider and GitHub credentials with least-privilege access. A published AI-generated entry is present, but full repeatable autonomous operation should not be claimed until the generator, orchestrator, credentials and deployment workflow have been verified end to end.

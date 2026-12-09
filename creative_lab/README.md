# Frozen Ananas Creative Lab

The Creative Lab runs directly in GitHub Actions. No n8n service is necessary.

## One-time setup

Create two GitHub Actions repository **secrets** under Settings → Secrets and variables → Actions:
- `OPENAI_API_KEY`: your OpenAI API key with image API access and billing.
- `GH_PUBLISH_TOKEN`: a **fine-grained GitHub personal access token**, with Contents: Read and write, restricted to `wwhatever/frozen-ananas-ecosystem`. A dedicated token is used to push changes that trigger the existing GitHub Pages deployment. Never place a token in source code.

Go to Actions → **Frozen Ananas Autonomous Creative Lab** → Run workflow. Choose **dry-run** first: it makes no paid calls and does not publish. Next choose **publish** for a paid test; the critic may reject the work, so a run is not guaranteed to publish.

Only after a successful end-to-end publication, create the repository **variable** `FA_AUTONOMOUS_ENABLED` = `true` in Settings → Secrets and variables → Actions → Variables. The schedule is already configured for **09:00 and 21:00 Europe/Zurich** (including daylight saving time). Set that variable to `false` to pause. Scheduled workflows can be delayed by GitHub.

## Creative cycle

1. Read the published catalogue and public experiment memory.
2. Optionally read Met Museum public-domain metadata and OpenAlex research metadata (source failure does not block creation).
3. Invent a new original concept without a prescribed artistic style.
4. Generate an immersive 1536×1024 image directly into the GitHub Actions runner as a file.
5. Check a rough fingerprint against previous work; an independent vision model scores composition, distinctiveness, immersion and technical quality. Every score must be at least 7, with no issues.
6. If accepted, save an image to `artworks/<id>/master.jpg`, update `gallery.json`, and record provenance and the critic results. The website displays the new image automatically after GitHub Pages redeploys.
7. If rejected or blocked, log the outcome but do not publish the image or retry the blocked request.

There is a **maximum of two successful publications per local Geneva day**, including manual testing. Two slots are attempted; successful publication is not guaranteed. The image-similarity check is approximate and the AI critic cannot prove originality, licensing or copyright clearance.

## Operational notes

- `creative_lab/history.jsonl` is public. It may contain creative prompts. Do not use confidential sources.
- Source images are not copied from Met or scientific papers; their metadata only inspires conceptual exploration.
- GitHub branch-protection restrictions may block direct pushes. A personal access token must be permitted to write to the repository.
- The workflow uses a dedicated publisher token because commits created with the default GitHub Actions token may not trigger downstream page deployments.
- The live repository, Pages storage, image generation and model critiques can generate costs.
- To validate locally: `pip install -r creative_lab/requirements.txt` then `FA_MODE=dry-run python -m creative_lab.run`.

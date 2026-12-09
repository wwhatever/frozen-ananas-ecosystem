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
2. Explore four independently checked, metadata-only sources: Met Museum (material culture), OpenAlex (scientific papers), Open Library (literature and cultural history), and World Bank (statistics). A changing theme selects queries and past history discourages immediate repeats. At least two distinct source domains must return valid records before creation. Met records require an explicit public-domain flag; book text and research figures are never considered licensed by catalogue metadata. Source failures are logged.
3. Invent a concept without a prescribed style, record its conceptual necessity, and explicitly identify two predictable AI-image defaults to avoid.
4. Generate an immersive 1536×1024 image directly into the GitHub Actions runner as a file.
5. Check a rough fingerprint against previous work; an independent vision model scores composition, distinctiveness, immersion and technical quality. Require a stricter adversarial critique: technical, composition, and immersion scores at least 7; conceptual strength and distinctiveness at least 8; no unresolved predictable elements or blocking issues. The critic must articulate both the strongest objection and concrete evidence of surprise.
6. Only if selected, save an image to `artworks/<id>/master.jpg`, update `gallery.json`, and record provenance and the critic results. The homepage displays only selected, featured images after GitHub Pages redeploys; the Archive retains earlier experiments.
7. If rejected or blocked, log the outcome but do not publish the image or retry the blocked request.

There is a **maximum of two successful publications per local Geneva day**, including manual testing. Two slots are attempted; successful publication is not guaranteed. The image-similarity check is approximate and the AI critic cannot prove originality, licensing or copyright clearance. External-source checks validate source metadata and usage constraints, not that every artistic claim in the source is true.

## Operational notes

- `creative_lab/history.jsonl` is public. It may contain creative prompts. Do not use confidential sources.
- Source images are not copied from Met or scientific papers; their metadata only inspires conceptual exploration.
- GitHub branch-protection restrictions may block direct pushes. A personal access token must be permitted to write to the repository.
- The workflow uses a dedicated publisher token because commits created with the default GitHub Actions token may not trigger downstream page deployments.
- The live repository, Pages storage, image generation and model critiques can generate costs.
- To validate locally: `pip install -r creative_lab/requirements.txt` then `FA_MODE=dry-run python -m creative_lab.run`.

## Editorial selection update (9 December 2026)

The Creative Lab code now varies research themes across four domains, fails closed when fewer than two independent source domains are available, and asks for conceptual necessity, predicted clichés and a stricter independent critique before featuring an artwork. The code was changed in GitHub but **has not been verified with a full paid generation run here**. See `docs/editorial-selection.md` for the policy. A dry-run still only validates setup and does not exercise external searches or model decisions.

## Expanded discovery (December 2026)

`creative_lab/discovery.py` isolates source adapters and retains an auditable `discovery` field in each attempt's history. The selection changes with dates and logged experiment count, with recent-theme and duplicate URL avoidance. It is bounded to four lightweight public API requests (plus one Met object record), and uses source *metadata* only. The idea generator must find a non-literal connection across at least two source domains. Source descriptions are not proof of underlying scientific claims. A failed search never authorizes invented sources.

API endpoints may change, rate-limit, or require access credentials; if fewer than two independent records are verified, the run rejects rather than synthesizing citations. An automated generator is still no substitute for a human rights/originality review.

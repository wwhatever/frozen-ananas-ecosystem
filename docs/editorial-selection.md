# Frozen Ananas — editorial selection policy

## Principle

Experiment freely. Publish selectively. A failed or unselected image is useful creative memory, not a reason to fill the public gallery. Publication has no quota or fixed cadence.

## Selection gate (for future automation)

A technical or safety pass is necessary but never sufficient.

1. **Conceptual necessity:** State the artistic question in one sentence and explain why the visual form is necessary to explore it.
2. **Predictability challenge:** Identify at least two obvious outputs an image generator would likely produce from the concept. Explain concretely how the candidate avoids or transforms them. Familiarity is not automatically disqualifying, but merely polished versions of those defaults should not pass.
3. **Distinctiveness evidence:** Compare against the existing archive and recent rejected candidates. Note actual similarities in motifs, composition and concept. Do not claim external originality without a documented search.
4. **Independent adversarial critique:** An evaluator must make the strongest case against publication, including visual clichés, shallow symbolism and likely model defaults. High technical scores cannot override an unresolved originality objection.
5. **Transparency:** Confirm provenance, rights review, original master, method, date, AI/human contribution, and critique. Reject incomplete records.
6. **Editorial decision:** Record `selected`, `experimental`, or `rejected` with a short rationale. If uncertain, keep it experimental. Do not fabricate a quota-driven release.

This is an editorial policy and data convention, **not** evidence that the Creative Lab generator or its automation currently enforces it.

## Catalogue contract

Existing `status` values remain unchanged for compatibility. A published entry can have an optional `curation` object:

```json
{
  "classification": "selected",
  "featured": true,
  "reviewed_at": "2026-12-09",
  "editorial_note": "Specific rationale for selection."
}
```

A non-featured work may have `classification: "early_experiment"` and `featured: false`. Prototype demos use `classification: "prototype"` and `featured: false`. The immersive homepage displays only explicitly featured, non-demo works. The archive preserves the other published records in distinct sections.

**Publication safety:** `featured: true` must not be set automatically just because an image generation or technical validation step succeeds. The orchestration or publishing workflow must implement and verify the independent critique and editorial gate before it can automatically feature future work.

## First case: Aurora of Hidden Grain

This early AI-generated work was originally approved by a critic that already noted familiar aurora framing. The later editorial review found that the imagery was polished but too predictable for the featured collection. It remains accessible as an early experiment. Original metadata, provenance and critique remain intact and must not be rewritten to pretend it was never approved.

## No aesthetic prison

The aim is not to ban auroras, atmospheric landscapes, specific colours or photorealism. It is to reward artistic thought and surprising transformations, including surprising work in familiar genres. An uncomfortable, imperfect candidate can be more compelling than an exceptionally smooth cliché.

## Next verification

Audit the actual generator's prompt, critique and publication code; add and test the editorial gate upstream of catalogue writes. The front-end display filter alone does not control the creation pipeline.

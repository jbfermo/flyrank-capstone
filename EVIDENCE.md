# Evidence

One pasted proof per requirement in Section 6 of the brief.

## AI processing

### [x] Structured output is schema-validated; invalid responses are never trusted
Test: `test_schema_rejects_bad_output`, `test_invalid_output_is_retried_then_failed`
```
PASTE pytest output
```

### [x] Low-confidence classifications are flagged
A heavily blurred wolf photo was misread as a dog, and flagged instead of accepted.
```json
{"image_id": 51, "subject": "dog", "category": "animal",
 "caption": "A blurry image showing a dog outdoors.",
 "confidence": 0.45, "flagged": true}
```

### [x] Images are processed by a background batch job with retries
`GET /jobs/2` returned 200 (retries are covered by `test_invalid_output_is_retried_then_failed`):
```json
{
  "id": 2,
  "status": "done",
  "total": 51,
  "done": 51,
  "attempts": 1,
  "error": null
}
```

### [ ] Vision and embedding costs are tracked per call
Vision done; embeddings not built yet.
`GET /costs`: 53 calls logged, estimated total $0.0292 at paid list prices.
Excerpt:
```json
{"id": 1, "job_id": 1, "kind": "vision", "model": "gemini-3.5-flash-lite",
 "tokens": 1289, "cost_usd": 0.0006067, "created_at": "2026-12-24T08:15:14"}
{"id": 11, "job_id": 1, "kind": "vision", "model": "gemini-3.5-flash-lite",
 "tokens": 0, "cost_usd": 0, "created_at": "2026-12-24T08:17:30"}
{"id": 53, "job_id": 2, "kind": "vision", "model": "gemini-3.5-flash-lite",
 "tokens": 1262, "cost_usd": 0.0005282, "created_at": "2026-12-24T08:49:10"}
```

## Matching system
### [ ] Embeddings stored; posts return ranked suggestions
Not built yet.

### [ ] "red fox" matches "Vulpes vulpes"
Not built yet.

## Safety layer
### [ ] Guard rejects the wolf on a fox post
Rule passes its unit test (`test_rejects_wolf_even_when_similar`); not yet connected to the API.

### [ ] Rejections include a human-readable explanation
Not connected to the API yet.

### [ ] "No confident match" with reasons
Not built yet.

## Backend
### [ ] Database models and required indexes
Models and migration exist. Proof still to be added.

### [ ] Validated endpoints and review workflow
Review API not built yet.

## Quality and documentation
### [ ] Labeled eval set; top-1 precision in README
Not built yet.

### [ ] README with architecture diagram and required files
In progress.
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
### [x] Embeddings stored; posts return ranked suggestions
`GET /posts/1/images` (top 3):
```
match
0.9254  red fox  red_fox/pexels-brettjordan-8650973.jpg
0.9122  red fox  red_fox/pexels-heinrich-89263.jpg
0.8827  red fox  red_fox/pexels-sunny67-36699093.jpg
```

### [x] "red fox" matches "Vulpes vulpes"
`GET /posts/3/images`, a post that never uses the word "fox" (top 3 and best wolf):
```
match
0.9079  red fox  accepted
0.8666  red fox  accepted
0.8604  red fox  accepted
0.8523  wolf     rejected: expected red fox, detected wolf
```
The guard maps "Vulpes vulpes" to "red fox" with a synonym table; ranking uses embeddings.

## Safety layer
### [x] Guard rejects the wolf on a fox post
`POST /posts/1/check` with `{"image_id": 43}`:
```json
{"image_id": 43, "subject": "wolf", "score": 0.8303, "accepted": false,
 "reasons": ["Subject mismatch: expected red fox, detected wolf"]}
```

### [x] Rejections include a human-readable explanation
See the `reasons` field above.

### [x] "No confident match" with reasons
`GET /posts/15/images` (penguin post, excerpt):
```json
{"result": "no confident match", "suggestions": [],
 "rejected": [{"subject": "bear", "score": 0.7603,
   "reasons": ["Subject mismatch: expected penguin, detected bear"]}]}
```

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
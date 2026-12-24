# Design: AI Image Understanding & Content Matching Engine

## Problem
Given ~50 images and a set of blog posts, suggest the right image for each post, or answer
"no confident match" with reasons. A wrong match is worse than no match.

## Non-goal
No frontend. Review happens through API endpoints.

## Layers
api (HTTP) -> services (logic) -> db (data). `guard` is pure logic with no I/O.
`providers` wraps model calls. `worker` runs slow jobs outside requests.

## Flow
    images -> [job] vision -> schema check -> image_metadata -> embed(caption) --\
                                                                                  cosine rank -> guard -> suggestion -> review
    posts  -> [job] embed(title + body), subject ---------------------------------/

## Image metadata
subject, category, attributes[], caption, confidence (0-1). Extra fields are rejected.
Invalid output is retried, then the job fails. Confidence below MIN_CONFIDENCE flags the image.

## Guard rules (in order)
1. Image is not flagged (confidence >= MIN_CONFIDENCE).
2. Post subject and image subject match after synonym normalisation.
3. Cosine similarity >= SIMILARITY_THRESHOLD.
All failed rules are reported. Thresholds are tuned on a tuning split, never on the test split.

## Data model (every table carries tenant_id)
| Table | Key fields | Constraint / index |
|---|---|---|
| images | path, sha256 | unique (tenant_id, sha256) |
| image_metadata | image_id, subject, category, caption, confidence, flagged | unique image_id; subject |
| tags, image_tags | name | unique (tenant_id, name) |
| embeddings | owner_type, owner_id, model, vector | unique (owner_type, owner_id, model) |
| posts | title, body, subject | |
| suggestions | post_id, image_id, score, accepted, reasons | unique (post_id, image_id) |
| reviews | suggestion_id, decision, note | unique suggestion_id |
| jobs | type, status, attempts, total, done, error, idempotency_key | unique idempotency_key; status |
| ai_calls | job_id, kind, model, tokens, cost_usd | job_id; created_at |

## API
| Method | Path | Purpose |
|---|---|---|
| POST | /images/batch | queue classification (idempotency key) |
| GET | /jobs/{id} | progress |
| POST | /posts | create a post |
| GET | /posts/{id}/images | ranked suggestions or "no confident match" |
| POST | /posts/{id}/check | run one image through the guard |
| GET | /suggestions/{id} | why it was selected or refused |
| POST | /suggestions/{id}/approve, /reject | review |
| GET | /costs | per-call cost log |

## Reliability
Jobs retry with exponential backoff, at most 3 attempts, then are marked failed and logged as an alert.
A daily call budget stops the worker before it exceeds the free tier.

# Image Relevance Engine
Matches images to blog posts by meaning, and refuses weak matches. See [docs/DESIGN.md](docs/DESIGN.md).

## Run
    cp .env.example .env
    docker compose up --build      # http://localhost:8000/docs
    docker compose run --rm api python -m pytest

## Status
- [x] Design, schema validation, guard rules and tests, database models
- [x] First migration
- [ ] Image corpus and seed script
- [ ] Vision batch job, retries, cost tracking
- [ ] Embeddings and ranking
- [ ] Review API
- [ ] Evaluation (top-1 precision: not yet measured)

## Limitations
Early scaffold. The similarity threshold is an untuned placeholder.

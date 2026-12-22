# CineMind architecture

## Request lifecycle
1. **Intent** parses the ask into structured constraints (mood, occasion, runtime,
   language, era, rating floor, avoid-list, reference movie) and refuses injection.
2. **Taste** loads the guest's weighted profile and exclusion sets (watched/disliked).
3. **Retrieval** embeds the query + reference movie with TF-IDF and scores the catalogue.
4. **Ranking** combines semantic (0.42), taste fit (0.28), quality (0.18) and a
   constraint-satisfaction bonus, then applies an MMR diversity penalty (0.18 × max
   similarity to already-selected). Group mode replaces taste fit with a consensus score
   (0.6 × min + 0.4 × mean across members).
5. **Explainer** writes grounded reasons from catalogue fields only.
6. **Critic** enforces hard constraints, swapping violators for next-best candidates and
   logging every intervention into the trace.

## Trade-offs
- TF-IDF instead of neural embeddings: zero-key, serverless-safe, explainable; the
  `TfidfIndex` interface is the seam for pgvector/OpenAI embeddings later.
- Catalogue in code (126 titles): instant cold starts on serverless; TMDB enrichment is
  the path to a real catalogue.
- Guest profiles keyed by browser id: frictionless demo; JWT admin guards traces/evals.
- Ephemeral SQLite on Vercel: fine for demo; `DATABASE_URL` switches to Postgres.

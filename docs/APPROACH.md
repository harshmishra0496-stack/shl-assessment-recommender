# Approach: Conversational SHL Assessment Recommender

## Design

The service is a stateless FastAPI application with the exact required endpoints: `GET /health` and `POST /chat`. Each `/chat` request carries the full message history. The agent reconstructs state from that history on every call, so there is no server-side conversation memory.

The agent follows a small decision policy:

1. Refuse prompt-injection and off-topic requests.
2. Detect comparison requests and answer only from catalog rows.
3. Clarify vague requests before recommending.
4. Rank catalog assessments and return 1-10 structured recommendations.

This deterministic-first design was chosen because the evaluator enforces schema compliance, catalog-only URLs, an 8-turn limit, and a 30-second timeout. Avoiding mandatory LLM calls makes the system faster and less fragile on free hosting.

## Catalog and Retrieval

The checked-in catalog is `data/catalog.json`. Each row contains name, URL, test type, category, description, skills, job families, aliases, and keywords. URLs are SHL catalog/product URLs. The `scripts/scrape_catalog.py` script can refresh/enrich the catalog from public SHL product pages using only Python standard-library code.

Retrieval uses a hybrid lexical scorer:

- token overlap with inverse document frequency,
- synonym expansion for common hiring language,
- type boosts for personality, cognitive, coding, technical, simulation, and behavioral requests,
- alias handling for comparison queries such as OPQ vs GSA.

The final response is always assembled from catalog rows, which prevents generated names or URLs from leaking into recommendations.

## Prompt and Conversation Handling

The app does not require an LLM prompt at runtime. The equivalent "context engineering" is implemented as explicit conversation parsing:

- all user turns are combined to preserve refinements,
- the latest user turn is checked for refusal and comparison behavior,
- vague inputs trigger one concise clarification question,
- changed constraints such as "add personality tests" are applied to the full accumulated context.

This keeps behavior predictable for automated replay traces where users may answer out of order or say they have no preference.

## Evaluation

I used focused tests for the hard evaluator risks:

- schema compliance,
- `/health` readiness,
- no recommendations for vague first turns,
- Java developer recommendations,
- refinement to personality tests,
- OPQ vs GSA comparison,
- off-topic refusal.

Further improvement should use SHL's public conversation traces once downloaded. For each trace, record the final recommendations and compute Recall@10 against the expected shortlist. The fastest path to improve score is to expand `catalog.json` with every Individual Test Solution and add synonyms from missed trace failures.

## What Did Not Work

Relying on a live LLM for every turn is attractive but risky for this assignment: it can drift from the response schema, hallucinate URLs, or exceed latency limits. A pure keyword search also underperforms when users describe roles indirectly. The submitted design uses deterministic control flow with synonym-expanded retrieval as a middle ground.

## AI Tooling

AI assistance was used to scaffold code, tests, and documentation. The runtime system itself does not depend on AI-generated responses; it uses catalog-grounded deterministic retrieval.

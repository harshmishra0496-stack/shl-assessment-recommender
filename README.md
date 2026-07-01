# Conversational SHL Assessment Recommender

FastAPI project for the SHL AI Intern take-home assignment.

## What It Does

- Exposes `GET /health` and `POST /chat`.
- Accepts stateless conversation history.
- Clarifies vague hiring requests before recommending.
- Recommends 1-10 SHL catalog assessments with `name`, `url`, and `test_type`.
- Handles refinements such as "add personality tests".
- Compares known assessments such as OPQ and GSA.
- Refuses off-topic, legal, and prompt-injection requests.

## Project Structure

```text
app/
  main.py          FastAPI endpoints
  agent.py         conversation policy
  retrieval.py     hybrid catalog search
  catalog.py       catalog loading
  guardrails.py    refusal checks
data/
  catalog.json     SHL assessment catalog seed
scripts/
  scrape_catalog.py
tests/
  test_api.py
docs/
  APPROACH.md
```

## Run Locally

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Health check:

```bash
curl http://localhost:8000/health
```

Chat example:

```bash
curl -X POST http://localhost:8000/chat ^
  -H "Content-Type: application/json" ^
  -d "{\"messages\":[{\"role\":\"user\",\"content\":\"Hiring a mid-level Java developer who works with stakeholders\"}]}"
```

## Run Tests

```bash
pytest
```

## Refresh Catalog

The checked-in catalog is ready to use. To enrich it from SHL public pages:

```bash
python scripts/scrape_catalog.py
```

After refreshing, run:

```bash
pytest
```

## Deploy On Render

1. Push this folder to a GitHub repository.
2. Create a new Render Web Service.
3. Use:
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
4. Set health check path to `/health`.
5. Submit the deployed base URL in the assignment form.

The included `render.yaml`, `Procfile`, and `Dockerfile` support common deployment paths.

## API Contract

`GET /health`

```json
{"status": "ok"}
```

`POST /chat`

Request:

```json
{
  "messages": [
    {"role": "user", "content": "Hiring a Java developer who works with stakeholders"}
  ]
}
```

Response:

```json
{
  "reply": "Based on the role details so far, here are 10 SHL catalog assessments that best match the need.",
  "recommendations": [
    {
      "name": "Java 8 (New)",
      "url": "https://www.shl.com/products/assessments/skills-and-simulations/technical-skills/",
      "test_type": "K"
    }
  ],
  "end_of_conversation": true
}
```

## Best Submission Checklist

- Deploy the API and confirm `/health` returns `{"status":"ok"}`.
- Send several `/chat` requests and confirm the schema never changes.
- Update `data/catalog.json` with any extra SHL Individual Test Solutions from the public traces.
- Keep `docs/APPROACH.md` under two pages when exported or pasted into the form.
- Mention deterministic guardrails, catalog-only URLs, and Recall@10 evaluation in the submission.

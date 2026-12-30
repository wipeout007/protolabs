# Box Packing Service

Takes a list of packages and returns how many shipping boxes are needed to ship them.

## Run

With Docker (single command):

    docker compose up --build

Without Docker (Python 3.12 or 3.13):

    python -m venv .venv
    source .venv/bin/activate        # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    python -m app

The service listens on http://127.0.0.1:8000. Interactive docs: `/docs`. Health check: `/health`.

### PyCharm

1. Open the project folder.
2. Settings > Project > Python Interpreter > Add a new virtualenv (Python 3.12).
3. Install `requirements-dev.txt` when PyCharm offers, or run `pip install -r requirements-dev.txt`.
4. Run the **Run service** configuration (or run module `app`).

## Test and check

    pytest
    pytest --cov=app --cov-report=term-missing
    ruff check .
    mypy

## API

`POST /api/v1/shipments/box-count`

    curl -s http://127.0.0.1:8000/api/v1/shipments/box-count \
      -H "Content-Type: application/json" \
      -d '[{"id":123,"width":10,"height":10,"length":10,"weight":5},
           {"id":125,"width":5,"height":5,"length":10,"weight":10}]'

Response:

    {"box_count":1,"boxes":[{"box_type":"B","package_ids":[123,125],"total_weight":15}]}

Field rules: all five fields are required and unknown fields are rejected. `id` is a unique
positive integer. `width`, `height`, `length` and `weight` are JSON numbers greater than 0,
at most 1,000,000, with at most 3 decimal places.

### Errors

    {"error": {"code": "...", "message": "...", "details": [], "request_id": "..."}}

| Status | Code | When |
|---|---|---|
| 400 | `MALFORMED_JSON` | Body is not valid JSON |
| 400 | `INVALID_REQUEST_BODY` | Body is missing or not an array |
| 404 / 405 | `NOT_FOUND` / `METHOD_NOT_ALLOWED` | Wrong URL or method |
| 413 | `PAYLOAD_TOO_LARGE` | Body over 1 MiB |
| 422 | `VALIDATION_ERROR` | A field is missing or invalid |
| 422 | `DUPLICATE_PACKAGE_ID` | The same id appears twice |
| 422 | `TOO_MANY_PACKAGES` | Over 1,000 packages |
| 422 | `UNPACKABLE_PACKAGES` | A package fits no box; all such ids are listed |
| 500 | `INTERNAL_ERROR` | Unexpected failure; details are only in the logs |

`details` is capped at 50 entries. An empty array returns `200` with `box_count: 0`.

## Assumptions

- Data is in positive integer instead of float.
- Packages can be rotated in any of the six axis-aligned orientations.
- One unpackable package rejects the whole request, so a count is never partial.
- Units are those of the box catalogue.
- Stacking strength, fragility and support under a package are not considered.

## Packing approach

First Fit Decreasing with corner-point placement (see `app/domain/packer.py`). It is a
heuristic, so the count is not guaranteed to be the minimum.

Box C can contain both A and B and carries more weight, so new boxes are opened as the largest
type that fits. Each filled box is then repacked into the smallest type that still takes its
content.

Observed timing for 1,000 packages was under 2 seconds on the development machine. Time grows
faster than linearly with the number of packages.

## Box catalogue

Edit `app/catalogue/boxes.json` and restart. It is validated at startup (positive whole numbers,
unique names).

## Configuration

Environment variables or a `.env` file (see `.env.example`): `BOXPACK_HOST`, `BOXPACK_PORT`,
`BOXPACK_LOG_LEVEL`, `BOXPACK_MAX_PACKAGES`, `BOXPACK_MAX_BODY_BYTES`, `BOXPACK_DOCS_ENABLED`.

## Logging

One line per request with a request id (also returned as `X-Request-ID`). `INFO`: requests and
packing results. `WARNING`: rejected requests. `ERROR`: unexpected failures with traceback.
`DEBUG`: box-opening decisions.

## Project layout

    app/
      api/        routes, middleware, global error handlers
      schemas/    request and response models
      services/   business rules
      packing/    packing algorithm (no web framework code)
      domain/     core types
      catalogue/  boxes.json and loader
      core/       settings, logging, exceptions
    tests/        unit and API tests

## Known limitations and next steps

- Dependencies are pinned to 2024 releases as required. Later security advisories affect some
  of them; upgrade before any real deployment (check with `pip-audit -r requirements.txt`).
- No authentication or rate limiting (out of scope).
- A better heuristic (several sort orders, keeping the best result) could reduce box counts.

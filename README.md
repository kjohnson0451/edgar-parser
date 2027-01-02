# edgar-parser

Python service in Edgar Pipeline that parses SEC EDGAR filings into
structured data. It receives filings from `edgar-fetcher` and hands parsed
results to `edgar-store`.

`edgar-store` can't accept filings yet. Until it can, parsed filings are logged
and discarded.

## Requirements

- [uv](https://docs.astral.sh/uv/). uv installs the Python version pinned
  in `.python-version` on first use.

## Run locally

```bash
uv sync
uv run uvicorn edgar_parser.main:app --host 0.0.0.0 --port 8000
```

Check it's up:

```bash
curl localhost:8000/healthz
```

## Run with Docker

```bash
docker build -t edgar-parser:0.1.0 .
docker run --rm -p 8123:8000 edgar-parser:0.1.0
```

This uses port 8123 because the kind cluster in `edgar-pipeline` uses 8000.
Check it's up from another terminal:

```bash
curl localhost:8123/healthz
```

## API

`POST /api/v1/filings` takes a `FilingEnvelope`, defined in `edgar-schemas`.
Only form type `4` is supported.

| Status | Meaning | Retry? |
|---|---|---|
| 200 | The filing was parsed | No |
| 422 | The filing can't be parsed. The reason is in `detail`. | No |
| 500 | The envelope is invalid, or something unexpected failed | Yes |

FastAPI's interactive API docs are at `/docs`.

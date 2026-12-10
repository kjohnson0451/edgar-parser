# edgar-parser

Python service in Edgar Pipeline that parses SEC EDGAR filings into
structured data. It receives filings from `edgar-fetcher` and hands parsed
results to `edgar-store`.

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

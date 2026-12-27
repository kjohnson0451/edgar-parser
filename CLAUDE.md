# edgar-parser

@../edgar-docs/project-context.md

## Commands
- Install: `uv sync`
- Check everything CI checks: `uv run ruff check && uv run ruff format --check && uv run mypy && uv run pytest -v`
- Regenerate types: `make generate`

## This repo
- `src/edgar_parser/filing_envelope_generated.py` is generated. Don't edit it.
- Route handlers stay thin. Parsing code knows nothing about HTTP.
- Shares and prices are `Decimal`, never float.
- FastAPI returns 422 for validation errors by default. Override that to 500
  (ADR-0007).
- Relevant ADRs: 0002, 0004, 0006, 0007.

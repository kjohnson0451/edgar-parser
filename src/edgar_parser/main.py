import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from edgar_parser.errors import UnparseableFilingError
from edgar_parser.filing_envelope_generated import FilingEnvelope
from edgar_parser.filing_store import FilingStore, LoggingFilingStore
from edgar_parser.process_filing import process_filing

# Uvicorn only configures its own loggers. Without this, INFO messages from
# this package are dropped.
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s"
)
logger = logging.getLogger(__name__)

app = FastAPI(title="edgar-parser")

# Temporary: a 200 should mean edgar-store has the filing (ADR-0004), but
# this store only logs it.
filing_store: FilingStore = LoggingFilingStore()


@app.exception_handler(UnparseableFilingError)
def respond_unparseable_filing(
    request: Request, error: UnparseableFilingError
) -> JSONResponse:
    """Return 422, which tells the caller never to retry this filing."""
    return JSONResponse(status_code=422, content={"detail": str(error)})


@app.exception_handler(RequestValidationError)
def respond_invalid_envelope(
    request: Request, error: RequestValidationError
) -> JSONResponse:
    """Return 500 instead of FastAPI's default 422, so the caller retries.

    An invalid envelope points to a contract mismatch between services, not
    a bad filing (ADR-0007).
    """
    # Each error's "input" can hold the whole filing, so leave it out.
    problems = [
        {"loc": problem["loc"], "type": problem["type"], "msg": problem["msg"]}
        for problem in error.errors()
    ]
    logger.error("envelope failed schema validation: %s", problems)
    return JSONResponse(
        status_code=500,
        content={"detail": "envelope failed schema validation", "problems": problems},
    )


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """Liveness check for Kubernetes probes. Reports only that the process is up and serving HTTP."""
    return {"status": "ok"}


# Not async: FastAPI then runs it in a worker thread, so parsing doesn't
# block health checks.
@app.post(
    "/api/v1/filings",
    responses={
        422: {"description": "The filing can't be parsed. Don't retry."},
        500: {"description": "Invalid envelope or unexpected error. Retry later."},
    },
)
def receive_filing(envelope: FilingEnvelope) -> dict[str, str]:
    """Parse a filing and hand the result to the store."""
    process_filing(envelope, filing_store)
    return {"status": "ok"}

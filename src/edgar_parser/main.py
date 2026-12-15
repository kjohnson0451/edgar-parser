from fastapi import FastAPI

app = FastAPI(title="edgar-parser")


@app.get("/healthz")
def healthz() -> dict[str, str]:
    """Liveness check for Kubernetes probes. Reports only that the process is up and serving HTTP."""
    return {"status": "ok"}

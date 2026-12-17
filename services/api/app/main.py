"""FastAPI entry point for the VDR scaffold.

Only non-sensitive liveness/readiness endpoints are implemented. No VDR data,
authentication, file storage, or business routes exist yet.
"""

from fastapi import FastAPI
from pydantic import BaseModel


class HealthResponse(BaseModel):
    status: str
    service: str
    version: str
    stage: str


app = FastAPI(
    title="InvestMatch VDR API",
    description=(
        "Greenfield scaffold only. Protected VDR operations are not implemented. "
        "Do not use this service with real or confidential data."
    ),
    version="0.1.0",
)


@app.get("/health", response_model=HealthResponse, tags=["health"])
def health() -> HealthResponse:
    """Report that the API process is responding; not a production readiness claim."""
    return HealthResponse(
        status="ok",
        service="vdr-api",
        version=app.version,
        stage="scaffold",
    )

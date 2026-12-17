import asyncio

import httpx

from services.api.app.main import app


async def request_api(path: str) -> httpx.Response:
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as client:
        return await client.get(path)


def test_health_returns_scaffold_status() -> None:
    response = asyncio.run(request_api("/health"))

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "vdr-api",
        "version": "0.1.0",
        "stage": "scaffold",
    }


def test_openapi_exposes_only_health_route_for_now() -> None:
    response = asyncio.run(request_api("/openapi.json"))

    assert response.status_code == 200
    schema = response.json()
    assert schema["info"]["title"] == "InvestMatch VDR API"
    assert "/health" in schema["paths"]
    assert "/vdr" not in schema["paths"]

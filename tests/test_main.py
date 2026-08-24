from fastapi.testclient import TestClient


def test_root(client: TestClient) -> None:
    response = client.get("/")

    assert response.status_code == 200
    assert response.json() == {
        "name": "SMARTSCHOOL API",
        "status": "running",
        "docs": "/docs",
    }


def test_health_check(client: TestClient) -> None:
    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_check(client: TestClient) -> None:
    response = client.get("/api/v1/health/readiness")

    assert response.status_code == 200
    assert response.json() == {"status": "ready", "database": "ok"}


def test_openapi_schema(client: TestClient) -> None:
    response = client.get("/openapi.json")

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]
    assert "/api/v1/health/readiness" in response.json()["paths"]
    assert "/api/v1/auth/login" in response.json()["paths"]
    schema = response.json()
    assert schema["components"]["securitySchemes"]["bearerAuth"] == {
        "type": "http",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
    assert schema["paths"]["/api/v1/health"]["get"]["security"] == []
    assert schema["paths"]["/api/v1/auth/login"]["post"]["security"] == []
    assert schema["paths"]["/api/v1/auth/refresh"]["post"]["security"] == []
    assert set(schema["paths"]["/api/v1/users"]["post"]["responses"]) == {
        "201",
        "400",
        "401",
        "403",
        "404",
        "409",
        "422",
        "500",
    }
    assert schema["info"]["version"] == "3.2.0"


def test_not_found_uses_contract_error_shape(client: TestClient) -> None:
    response = client.get("/does-not-exist")

    assert response.status_code == 404
    assert response.json() == {"statusCode": 404, "message": "Not Found"}

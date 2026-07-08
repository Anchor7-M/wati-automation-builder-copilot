from fastapi.testclient import TestClient

from app.main import app


def test_api_generate_endpoint_returns_full_payload() -> None:
    client = TestClient(app)

    response = client.post(
        "/api/flows/generate",
        json={
            "prompt": "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article."
        },
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["flow"]["nodes"]
    assert payload["explanation"]
    assert "review" in payload
    assert payload["suggested_test_cases"]


def test_health_returns_ok() -> None:
    client = TestClient(app)

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def test_examples_returns_three_prompts() -> None:
    client = TestClient(app)

    response = client.get("/api/examples")

    assert response.status_code == 200
    assert len(response.json()) == 3


def test_generated_flow_can_be_fetched_validated_and_simulated() -> None:
    client = TestClient(app)
    generated = client.post(
        "/api/flows/generate",
        json={"prompt": "When a new contact messages us, ask if they are a buyer or seller, then route buyers to sales and send sellers our help article."},
    ).json()
    flow_id = generated["flow"]["id"]

    fetched = client.get(f"/api/flows/{flow_id}")
    validated = client.post(f"/api/flows/{flow_id}/validate")
    simulated = client.post(f"/api/flows/{flow_id}/simulate", json={"user_messages": ["buyer"]})

    assert fetched.status_code == 200
    assert validated.status_code == 200
    assert simulated.status_code == 200
    assert simulated.json()["status"] == "completed"


def test_raw_flow_validation_endpoint_works() -> None:
    client = TestClient(app)
    generated = client.post("/api/flows/generate", json={"prompt": "buyer seller"}).json()

    response = client.post("/api/flows/validate", json=generated["flow"])

    assert response.status_code == 200
    assert isinstance(response.json(), list)


def test_empty_prompt_returns_clean_validation_error() -> None:
    client = TestClient(app)

    response = client.post("/api/flows/generate", json={"prompt": "   "})

    assert response.status_code == 422
    assert "Prompt must not be empty" in response.text


import sqlite3
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

import app.main as main
import app.database as database


@pytest.fixture
def client(tmp_path, monkeypatch):
    """
    Create an isolated test database and mock OpenAI client.
    """

    test_db = tmp_path / "test_usage.db"

    # Use temporary database for testing
    monkeypatch.setattr(main, "DATABASE_PATH", test_db)
    monkeypatch.setattr(database, "DATABASE_PATH", test_db)

    database.initialize_database()

    # Reset daily budget for testing
    monkeypatch.setattr(main, "DAILY_BUDGET_USD", 1.0)

    # Create fake OpenAI response
    fake_response = SimpleNamespace(
        choices=[
            SimpleNamespace(
                message=SimpleNamespace(
                    content="Token counting measures the number of tokens."
                )
            )
        ],
        usage=SimpleNamespace(
            prompt_tokens=12,
            completion_tokens=8,
            total_tokens=20
        )
    )

    # Mock OpenAI API call
    class MockCompletions:

        def create(self, **kwargs):
            return fake_response

    class MockChat:

        def __init__(self):
            self.completions = MockCompletions()

    class MockOpenAI:

        def __init__(self):
            self.chat = MockChat()

    monkeypatch.setattr(
        main,
        "client",
        MockOpenAI()
    )

    return TestClient(main.app)


# ============================================
# TEST 1: HOME ENDPOINT
# ============================================

def test_home_endpoint(client):

    response = client.get("/")

    assert response.status_code == 200

    assert "running" in response.json()["message"].lower()


# ============================================
# TEST 2: SUCCESSFUL CHAT REQUEST
# ============================================

def test_successful_chat(client):

    response = client.post(
        "/chat",
        json={
            "message": "Explain token counting.",
            "model": "gpt-4o-mini",
            "max_tokens": 100
        }
    )

    assert response.status_code == 200

    data = response.json()

    assert data["answer"] == (
        "Token counting measures the number of tokens."
    )

    assert data["token_usage"]["estimated_input_tokens"] > 0

    assert data["token_usage"]["actual_input_tokens"] == 12

    assert data["token_usage"]["actual_output_tokens"] == 8

    assert data["token_usage"]["actual_total_tokens"] == 20

    assert data["cost_tracking"]["actual_cost_usd"] > 0


# ============================================
# TEST 3: SQLITE USAGE LOGGING
# ============================================

def test_usage_saved_in_database(client):

    response = client.post(
        "/chat",
        json={
            "message": "Test database logging.",
            "model": "gpt-4o-mini",
            "max_tokens": 100
        }
    )

    assert response.status_code == 200

    connection = sqlite3.connect(main.DATABASE_PATH)

    cursor = connection.cursor()

    cursor.execute("""
        SELECT model, prompt_tokens,
               completion_tokens, total_tokens, cost
        FROM usage_logs
    """)

    record = cursor.fetchone()

    connection.close()

    assert record is not None

    assert record[0] == "gpt-4o-mini"

    assert record[1] == 12

    assert record[2] == 8

    assert record[3] == 20

    assert record[4] > 0


# ============================================
# TEST 4: GET USAGE ENDPOINT
# ============================================

def test_get_usage(client):

    # First make a successful request
    client.post(
        "/chat",
        json={
            "message": "Check today's usage.",
            "model": "gpt-4o-mini",
            "max_tokens": 100
        }
    )

    response = client.get("/usage")

    assert response.status_code == 200

    data = response.json()

    assert data["total_tokens"] == 20

    assert data["total_calls"] == 1

    assert data["total_cost_usd"] > 0


# ============================================
# TEST 5: DAILY BUDGET LIMIT
# ============================================

def test_daily_budget_exceeded(client, monkeypatch):

    # Set a very small daily budget
    monkeypatch.setattr(
        main,
        "DAILY_BUDGET_USD",
        0.0000001
    )

    response = client.post(
        "/chat",
        json={
            "message": "Test daily budget.",
            "model": "gpt-4o-mini",
            "max_tokens": 100
        }
    )

    assert response.status_code == 429

    assert "Daily API budget exceeded" in (
        response.json()["detail"]["message"]
    )


# ============================================
# TEST 6: INVALID MODEL
# ============================================

def test_invalid_model(client):

    response = client.post(
        "/chat",
        json={
            "message": "Test invalid model.",
            "model": "invalid-model",
            "max_tokens": 100
        }
    )

    assert response.status_code == 400


# ============================================
# TEST 7: INVALID MAX TOKENS
# ============================================

def test_invalid_max_tokens(client):

    response = client.post(
        "/chat",
        json={
            "message": "Test invalid tokens.",
            "model": "gpt-4o-mini",
            "max_tokens": 0
        }
    )

    assert response.status_code == 422


# ============================================
# TEST 8: CONTEXT LIMIT EXCEEDED
# ============================================

def test_context_limit_exceeded(client, monkeypatch):

    # Simulate input tokens reaching the context limit
    monkeypatch.setattr(
        main,
        "count_tokens",
        lambda messages, model: main.MODEL_CONTEXT_LIMITS[model]
    )

    response = client.post(
        "/chat",
        json={
            "message": "Test context limit.",
            "model": "gpt-4o-mini",
            "max_tokens": 100
        }
    )

    assert response.status_code == 400

    assert "Context limit exceeded" in (
        response.json()["detail"]["message"]
    )

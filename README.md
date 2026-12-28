# Token Counting and Cost Tracking

A FastAPI application for estimating LLM input tokens, tracking actual API usage, calculating request costs, and recording usage in SQLite. The project uses `tiktoken` for pre-request token estimates and the OpenAI response usage fields for actual prompt and completion token counts.

> **Project status:** The API, cost calculations, SQLite persistence, daily budget check, and mocked API tests are implemented. The test run shared for this project completed with **8 passed**. A successful live OpenAI request has not yet been confirmed because the OpenAI account returned an insufficient-quota/no-credits error.

## Features

- Estimate chat input tokens with `tiktoken`.
- Validate estimated input plus requested output against configured model context limits.
- Estimate request cost before sending an API request.
- Read actual `prompt_tokens` and `completion_tokens` from the OpenAI response.
- Calculate actual request cost and compare it with the estimate.
- Store successful request usage in SQLite.
- Return today's total tokens, cost, and call count from `GET /usage`.
- Reject requests whose estimated cost would exceed the configured daily budget.
- Handle common OpenAI errors, including authentication, quota/rate-limit, connection, and API status errors.
- Test the endpoints without spending API credits by mocking the OpenAI client.

## Project Structure

```text
Token Counting and Cost Tracking/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── token_counter.py
│   ├── cost_tracker.py
│   ├── database.py
│   └── config.py
├── config/
│   └── pricing.json
├── logs/
│   └── usage.db              # Created when the app initializes
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_token_counter.py
│   └── test_cost_tracker.py
├── .env                      # Local secret; do not commit
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

The SQLite database is created at `logs/usage.db` when the application initializes. It should normally be excluded from version control.

## Technologies

- Python
- FastAPI and Uvicorn
- OpenAI Python SDK
- tiktoken
- SQLite
- Pydantic
- python-dotenv
- Pytest and HTTPX

## Requirements

- Python installed on your machine.
- An OpenAI API key and an API account with available API credits to make live requests.
- Internet access for live OpenAI API requests.

The automated API tests use a mocked OpenAI response and do not require an API key or API credits.

## Installation

### 1. Clone the repository

```bash
git clone https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking.git
cd Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking
```

### 2. Create and activate a virtual environment

Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 4. Configure the API key

Create a `.env` file in the project root:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
```

Do not commit `.env` or share the key in screenshots, logs, or source control. The `.env.example` file should contain only a placeholder.

## Pricing Configuration

Edit `config/pricing.json` to configure the model prices and daily budget. Example values used for this exercise:

```json
{
  "models": {
    "gpt-4o-mini": {
      "input_price_per_1m_tokens": 0.15,
      "output_price_per_1m_tokens": 0.60
    },
    "gpt-4o": {
      "input_price_per_1m_tokens": 2.50,
      "output_price_per_1m_tokens": 10.00
    },
    "gpt-4.1-mini": {
      "input_price_per_1m_tokens": 0.40,
      "output_price_per_1m_tokens": 1.60
    }
  },
  "daily_budget_usd": 1.00
}
```

These are **sample configuration values for the exercise**, not a statement of current provider prices. Verify the current pricing for the model and account before relying on cost estimates. Keep the configured model names, context limits, and pricing in sync.

## Run the Application

From the project root, start the development server:

```powershell
uvicorn app.main:app --reload
```

Open the interactive API documentation:

- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json
- Health endpoint: http://127.0.0.1:8000/

## API Endpoints

### `GET /` — Health check

Confirms that the FastAPI application is running.

Example response:

```json
{
  "message": "Token Counting and Cost Tracking API is running",
  "documentation": "/docs",
  "usage_endpoint": "/usage"
}
```

### `POST /chat` — Generate a response and track usage

Example request:

```json
{
  "message": "Explain token counting in LLMs.",
  "model": "gpt-4o-mini",
  "max_tokens": 500
}
```

The endpoint:

1. Validates that the requested model is configured.
2. Estimates input tokens with `count_tokens(messages, model)`.
3. Checks estimated input tokens plus requested output tokens against the configured context limit.
4. Estimates the request cost from the configured input and output prices.
5. Checks the estimated request cost against today's recorded spend and the daily budget.
6. Calls the OpenAI Chat Completions API.
7. Reads actual `response.usage.prompt_tokens` and `response.usage.completion_tokens`.
8. Calculates the actual cost, records the usage in SQLite, and returns the answer and usage comparison.

Example response shape (values are illustrative and depend on the prompt and API response):

```json
{
  "model": "gpt-4o-mini",
  "answer": "Token counting measures the tokens processed by a language model.",
  "token_usage": {
    "estimated_input_tokens": 12,
    "actual_input_tokens": 15,
    "actual_output_tokens": 35,
    "actual_total_tokens": 50,
    "token_difference": 3
  },
  "cost_tracking": {
    "estimated_cost_usd": 0.0003018,
    "actual_cost_usd": 0.00002325,
    "cost_difference_usd": -0.00027855
  },
  "daily_budget": {
    "daily_budget_usd": 1.0,
    "spent_today_usd": 0.00002325
  },
  "timestamp": "2026-12-28T12:00:00+05:30"
}
```

The values above are examples only; they are not measurements from a live request.

### `GET /usage` — Today's usage summary

Returns the accumulated usage for the current local date based on the timestamps recorded in SQLite.

Example response shape:

```json
{
  "date": "2026-12-28",
  "total_tokens": 50,
  "total_cost_usd": 0.00002325,
  "total_calls": 1,
  "daily_budget_usd": 1.0,
  "remaining_budget_usd": 0.99997675
}
```

The values above are illustrative. The endpoint reports successful requests that have been saved in the database.

## Token Counting

The `app/token_counter.py` module uses `tiktoken.encoding_for_model(model)` to select a tokenizer and counts message text plus estimated chat-formatting overhead.

Example:

```python
from app.token_counter import count_tokens

messages = [
    {
        "role": "user",
        "content": "Explain token counting."
    }
]

estimated_tokens = count_tokens(messages, "gpt-4o-mini")
print(f"Estimated input tokens: {estimated_tokens}")
```

The count is an estimate. Chat message framing, tool definitions, images, and other request features can add tokens not represented by this simple text-message estimator. The context-limit check uses the limits configured in the application; confirm these limits against the current model documentation before production use.

## Cost Calculation

Prices are configured per one million tokens. The calculation is:

```text
input_cost  = (prompt_tokens / 1,000,000) * input_price_per_1m_tokens
output_cost = (completion_tokens / 1,000,000) * output_price_per_1m_tokens
total_cost  = input_cost + output_cost
```

Before the API request, the application estimates cost using the estimated input count and requested maximum output tokens. After a successful API response, it calculates cost using actual prompt and completion token usage. The difference is returned for comparison.

The calculation is only as accurate as the prices in `config/pricing.json` and the usage fields returned by the provider.

## SQLite Usage Logging

The database is stored at:

```text
logs/usage.db
```

The `usage_logs` table stores:

| Column | Description |
|---|---|
| `id` | Auto-incrementing record ID |
| `timestamp` | Local timezone-aware request timestamp |
| `model` | Model name |
| `prompt_tokens` | Actual input/prompt token count |
| `completion_tokens` | Actual generated token count |
| `total_tokens` | Prompt plus completion tokens |
| `cost` | Calculated actual cost in USD |

Only successful API responses with usage information are recorded by the chat endpoint. Failed calls are not included in the successful-usage totals.

## Daily Budget Protection

The application calculates:

```text
projected_daily_cost = today's_recorded_cost + estimated_request_cost
```

When the projected cost is greater than `daily_budget_usd`, the application rejects the request with HTTP **429** before calling OpenAI.

This is an estimate-based application safeguard, not a guaranteed hard billing cap. Estimates can differ from actual usage, and concurrent requests can pass the check before either request has been recorded. Use provider-side spending limits and monitoring for additional protection.

## Error Handling

| HTTP status | Meaning |
|---|---|
| 200 | Successful request |
| 400 | Unsupported model or context-limit validation failure |
| 401 | Invalid OpenAI API key |
| 422 | Invalid request body, such as a non-positive `max_tokens` |
| 429 | Daily application budget exceeded, or OpenAI quota/rate limit response |
| 502 | Other upstream OpenAI API status error or missing usage data |
| 503 | OpenAI API connection failure |

The exact status for an OpenAI quota/rate-limit response is mapped to 429 by the application. The response message distinguishes the provider error from the application's daily-budget rejection.

## Testing

Run the API tests:

```powershell
python -m pytest tests/test_api.py -v
```

Run the complete test suite:

```powershell
python -m pytest -v
```

### Confirmed test run

The test output shared for this project reported:

```text
collected 8 items

tests/test_api.py::test_home_endpoint PASSED
tests/test_api.py::test_successful_chat PASSED
tests/test_api.py::test_usage_saved_in_database PASSED
tests/test_api.py::test_get_usage PASSED
tests/test_api.py::test_daily_budget_exceeded PASSED
tests/test_api.py::test_invalid_model PASSED
tests/test_api.py::test_invalid_max_tokens PASSED
tests/test_api.py::test_context_limit_exceeded PASSED

8 passed, 31 warnings
```

The API tests mock the OpenAI client and use a temporary SQLite database, so they do not consume API credits or write test records to the normal usage database. The 31 warnings shown were dependency deprecation warnings from the installed FastAPI/Starlette test stack; all eight tests passed.

## Security and Git

Ensure that `.gitignore` excludes secrets, virtual environments, test caches, and local database files:

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.pytest_cache/
logs/*.db
```

Commit `.env.example` with a placeholder only; never commit the real `.env` file or API key.

## Limitations and Future Improvements

- The tokenizer estimates text-message tokens and may not account for all provider-side message framing or multimodal payloads.
- Model context limits and pricing values require maintenance as provider models and pricing change.
- The budget check is estimate-based and not atomic across concurrent requests.
- SQLite is appropriate for this learning project; a production service with concurrent traffic may need a server database and transactional budget reservations.
- The current implementation uses the Chat Completions API and supports only models listed in the local pricing and context configuration.
- Live OpenAI functionality requires valid credentials and available API quota.

Possible future improvements include adding atomic budget reservations, configurable timezone handling, per-model usage summaries, CSV export, and integration tests against a provider account with available quota.

## Learning Outcomes

This project provides hands-on practice with:

- Tokenization using tiktoken.
- Model context-window validation.
- Estimated versus actual API token usage.
- Input/output token cost calculations.
- FastAPI endpoint development.
- OpenAI SDK integration and error handling.
- SQLite persistence.
- Daily budget checks.
- Mocking external services and testing with Pytest.

## Author

**Kalyana Sundar**

GitHub: https://github.com/kalyanasundar66

## Repository

https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking

# Token Counting and Cost Tracking

A FastAPI-based project that estimates LLM input tokens, calculates estimated and actual API costs, records successful usage in SQLite, and exposes a daily usage summary. It uses `tiktoken` for pre-request token estimates and OpenAI response usage fields for actual token counts.

> **Project status:** The implementation and mocked API tests have been exercised locally. The confirmed test run completed with **8 passed**. A successful live OpenAI call has not been confirmed: the account returned an insufficient-quota/no-credits response (HTTP 429).

## Features

- Estimate chat input tokens using `tiktoken`.
- Validate input plus requested output against configured model context limits.
- Estimate request cost before calling the provider.
- Read actual `prompt_tokens` and `completion_tokens` from the API response.
- Compare estimated and actual token counts and costs.
- Store successful API usage in SQLite.
- Return today's total tokens, cost, and call count from `GET /usage`.
- Apply an estimated daily budget check and reject requests with HTTP 429 when the projected cost exceeds the configured budget.
- Handle common OpenAI authentication, quota/rate-limit, connection, and API status errors.
- Test successful request flows with a mocked OpenAI client, without using API credits.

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
│   └── usage.db                 # Created at runtime; normally gitignored
├── Screenshots/
│   └── Screenshot_return 429.png
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_token_counter.py
│   └── test_cost_tracker.py
├── .env                         # Local secret; do not commit
├── .env.example
├── .gitignore
├── requirements.txt
└── README.md
```

## Screenshots

The `Screenshots/` folder contains a captured Swagger UI response showing the application's handling of an OpenAI quota/credit error. The provider error is mapped to HTTP 429 by the application's error handler.

![Swagger UI showing OpenAI API quota error returned as HTTP 429](Screenshots/Screenshot_return%20429.png)

If the screenshot does not render on GitHub, verify that the image file is committed at exactly this path and that the folder and filename capitalization and spacing match.

## Technologies Used

- Python
- FastAPI
- OpenAI Python SDK
- tiktoken
- SQLite
- Pydantic
- python-dotenv
- Uvicorn
- Pytest
- HTTPX

## Architecture and Request Flow

1. The client sends a prompt to `POST /chat`.
2. The application builds the chat messages and estimates input tokens using `tiktoken`.
3. The application checks the estimated input tokens plus requested output tokens against the configured context limit.
4. The application estimates request cost using the prices in `config/pricing.json`.
5. The projected cost is checked against today's recorded spend and the configured daily budget.
6. If the budget check passes, the application sends the request to OpenAI.
7. The application reads actual prompt and completion token counts from the response usage object.
8. Actual cost is calculated using configured model prices.
9. The successful request usage is stored in SQLite.
10. The response returns the generated answer, estimated and actual usage, cost comparison, and budget information.

## Installation and Setup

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

### 4. Configure the OpenAI API key

Create a `.env` file in the project root:

```dotenv
OPENAI_API_KEY=your_openai_api_key_here
```

Never commit the real `.env` file or expose the API key in screenshots, logs, or source control. The `.env.example` file should contain only a placeholder.

**Billing note:** ChatGPT subscriptions and OpenAI API billing are separate. Live requests require an API account with available quota/credits. Automated tests use a mock and do not require API credits.

### 5. Configure model prices and daily budget

Edit `config/pricing.json`. The following are the example values used in this exercise:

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

These are exercise configuration values, not a guarantee of current provider prices. Verify current pricing and supported model names before using the calculator for real billing estimates. Keep pricing and context-limit configuration synchronized.

## Run the Application

From the project root:

```powershell
uvicorn app.main:app --reload
```

Open:

- API root: http://127.0.0.1:8000/
- Swagger UI: http://127.0.0.1:8000/docs
- OpenAPI schema: http://127.0.0.1:8000/openapi.json

## API Endpoints

### `GET /` — Health check

Confirms that the API is running.

### `POST /chat` — Generate a response and track usage

Example request:

```json
{
  "message": "Explain token counting in LLMs.",
  "model": "gpt-4o-mini",
  "max_tokens": 500
}
```

The endpoint returns the generated answer, estimated input tokens, actual input and output tokens, actual total tokens, estimated cost, actual cost, cost difference, daily budget information, and timestamp.

Illustrative response shape (values vary by prompt and API response):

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

### `GET /usage` — Today's usage summary

Returns the total tokens, total recorded cost, and number of successful calls for the current local date.

Illustrative response shape:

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

The values above are examples, not live measurements.

## Token Counting

The `app/token_counter.py` module uses `tiktoken.encoding_for_model(model)` to select an encoding and count message text with an estimate for chat-formatting overhead.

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

Token counting is an estimate. Provider-side message framing, tool definitions, images, and other multimodal content can affect actual usage. Context limits are configured in the application and should be checked against current model documentation.

## Cost Calculation

The application uses prices per one million tokens:

```text
input_cost  = (prompt_tokens / 1,000,000) * input_price_per_1m_tokens
output_cost = (completion_tokens / 1,000,000) * output_price_per_1m_tokens
total_cost  = input_cost + output_cost
```

Before the API call, the estimate uses estimated input tokens and the requested maximum output tokens. After a successful response, actual cost uses the actual usage values:

```python
response.usage.prompt_tokens
response.usage.completion_tokens
```

The comparison is dependent on the accuracy and currency of the configured prices.

## SQLite Usage Logging

Usage is stored in `logs/usage.db` in the `usage_logs` table.

| Column | Description |
|---|---|
| `id` | Auto-incrementing record ID |
| `timestamp` | Timezone-aware request timestamp |
| `model` | Model name |
| `prompt_tokens` | Actual prompt/input tokens |
| `completion_tokens` | Actual generated tokens |
| `total_tokens` | Prompt plus completion tokens |
| `cost` | Calculated actual cost in USD |

The chat endpoint saves records for successful responses that include usage data. Failed requests are not included in successful-usage totals.

## Daily Budget Protection

The application calculates the projected spend as:

```text
projected_cost = today's_recorded_cost + estimated_request_cost
```

If the projected cost is greater than `daily_budget_usd`, the application rejects the request with HTTP **429** before making the OpenAI call.

This is an estimate-based safeguard, not a guaranteed hard spending cap. Estimates may differ from actual usage, and concurrent requests can pass the check before either is recorded. Provider-side spending limits and monitoring should be used for additional protection.

## Error Handling

| HTTP status | Description |
|---|---|
| 200 | Successful request |
| 400 | Unsupported model or context-limit validation failure |
| 401 | Invalid OpenAI API key |
| 422 | Invalid request body, such as non-positive `max_tokens` |
| 429 | Application daily budget exceeded or OpenAI quota/rate-limit error |
| 502 | Other upstream OpenAI API status error or missing usage data |
| 503 | OpenAI API connection failure |

## Testing

Run the API tests:

```powershell
python -m pytest tests/test_api.py -v
```

Run all tests:

```powershell
python -m pytest -v
```

### Confirmed test output

The test output shared during development reported:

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

The API tests mock the OpenAI client and use a temporary SQLite database. They do not use API credits or write test records into the normal usage database. The 31 warnings were deprecation warnings from the installed FastAPI/Starlette test dependencies; all eight tests passed.

## Limitations

- Token counts are estimates and may differ from provider-reported usage.
- Live requests require a valid OpenAI API key and available API quota/credits.
- Model prices and context limits must be maintained as provider offerings change.
- The daily budget check is estimate-based and is not atomic across concurrent requests.
- SQLite is suitable for this learning project but may not be appropriate for high-concurrency production workloads.
- Only configured models are supported.

## Security and Git

Ensure `.gitignore` excludes local secrets, virtual environments, test caches, and the local SQLite database:

```gitignore
.venv/
__pycache__/
*.py[cod]
.env
.pytest_cache/
logs/*.db
```

Commit `.env.example` with a placeholder only. Never commit the real `.env` file or API key.

## Learning Outcomes

- Tokenization and token estimation with tiktoken.
- Model context-window validation.
- Estimated versus actual prompt and completion token usage.
- Input/output token cost calculations.
- FastAPI endpoint development and OpenAI SDK integration.
- SQLite persistence and daily usage aggregation.
- Daily budget validation and HTTP error handling.
- Mocking external API calls and automated testing with Pytest.

## Author

**Kalyana Sundar**

GitHub: https://github.com/kalyanasundar66

## Repository

https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking

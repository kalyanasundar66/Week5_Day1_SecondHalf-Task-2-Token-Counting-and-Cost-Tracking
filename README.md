# Token Counting and Cost Tracking

## Project Overview

A FastAPI-based application that estimates LLM input tokens, tracks actual API token usage, calculates API costs, and stores usage records in an SQLite database.

The application integrates OpenAI API and `tiktoken` to estimate token consumption before requests and compares estimated usage against actual API response usage.

It also implements a daily spending budget mechanism to prevent requests when the estimated cost exceeds the configured budget.

## Objectives

- Count input tokens using `tiktoken`.
- Validate requests against model context limits.
- Estimate API costs before making requests.
- Read actual prompt and completion tokens from API responses.
- Calculate actual API costs using configured model prices.
- Compare estimated and actual token usage and costs.
- Store API usage records in SQLite.
- Provide a GET `/usage` endpoint.
- Implement a daily API budget limit with HTTP 429 responses.

## Project Structure

```text
Token Counting and Cost Tracking/
│
├── app/
│   ├── __init__.py
│   ├── config.py
│   ├── cost_tracker.py
│   ├── database.py
│   ├── main.py
│   └── token_counter.py
│
├── config/
│   └── pricing.json
│
├── logs/
│   └── usage.db
│
├── Screenshots/
│   └── Screenshot_return 429.png
│
├── tests/
│   ├── __init__.py
│   ├── test_api.py
│   ├── test_cost_tracker.py
│   └── test_token_counter.py
│
├── .env
├── .env.example
├── .gitignore
├── README.md
└── requirements.txt
```

## Screenshots

### OpenAI API Quota Error Handling

The following screenshot demonstrates the application's HTTP 429 error handling when the OpenAI account has insufficient API credits.

![OpenAI API quota error handling](Screenshots/Screenshot_return%20429.png)

The application correctly identifies the OpenAI quota error and returns a meaningful HTTP 429 response instead of an unhandled server error.

## Technologies Used

- Python
- FastAPI
- OpenAI API
- tiktoken
- SQLite
- Pydantic
- python-dotenv
- Pytest
- Uvicorn

## Architecture

1. The user submits a prompt through POST `/chat`.
2. The application estimates input tokens using `tiktoken`.
3. Estimated input and requested output tokens are checked against the model context limit.
4. The application estimates API cost using configured model pricing.
5. Estimated cost is checked against the daily budget.
6. The request is sent to the OpenAI API.
7. Actual prompt and completion token usage is extracted from the response.
8. Actual API cost is calculated.
9. Usage information is stored in SQLite.
10. The application returns the generated response and usage statistics.

## Installation and Setup

### 1. Clone the Repository

```bash
git clone https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking.git

cd Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking
```

### 2. Create Virtual Environment

```powershell
python -m venv .venv
```

### 3. Activate Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root.

```dotenv
OPENAI_API_KEY=your_openai_api_key
```

Never upload your actual API key to GitHub.

### 6. Pricing Configuration

Pricing is maintained in `config/pricing.json`.

Example:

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

These are example exercise values. Verify current provider pricing before using them for real billing estimates.

## Running the Application

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload
```

Application URL:

`http://127.0.0.1:8000`

Swagger documentation:

`http://127.0.0.1:8000/docs`

## API Endpoints

### 1. Home Endpoint

**GET /**

Checks whether the application is running.

### 2. Chat Endpoint

**POST /chat**

Accepts a prompt and returns an AI-generated response with token usage and cost information.

Example request:

```json
{
    "message": "Explain what token counting means in LLMs.",
    "model": "gpt-4o-mini",
    "max_tokens": 500
}
```

The response includes:

- Generated answer.
- Estimated input tokens.
- Actual input tokens.
- Actual output tokens.
- Actual total tokens.
- Estimated API cost.
- Actual API cost.
- Cost difference.
- Daily budget information.

### 3. Usage Endpoint

**GET /usage**

Returns today's accumulated API usage.

Example response:

```json
{
    "date": "2026-12-28",
    "total_tokens": 115,
    "total_cost_usd": 0.00006225,
    "total_calls": 1,
    "daily_budget_usd": 1.0,
    "remaining_budget_usd": 0.99993775
}
```

The values above are illustrative.

## Token Counting

The application uses `tiktoken` to estimate input tokens.

Example:

```python
messages = [
    {
        "role": "user",
        "content": "Explain token counting."
    }
]

tokens = count_tokens(
    messages,
    "gpt-4o-mini"
)

print(tokens)
```

The token estimator includes message-formatting overhead and model-specific context limits.

Actual API token usage may differ from the estimate.

## Cost Calculation

The application calculates API cost using:

```text
Input Cost =
(Input Tokens / 1,000,000) × Input Price

Output Cost =
(Output Tokens / 1,000,000) × Output Price

Total Cost =
Input Cost + Output Cost
```

Actual usage is obtained from:

```python
response.usage.prompt_tokens
response.usage.completion_tokens
```

Estimated and actual costs are compared to measure the accuracy of token and cost estimation.

## SQLite Usage Logging

Usage information is stored in:

```text
logs/usage.db
```

The `usage_logs` table contains:

| Column | Description |
|---|---|
| id | Unique record ID |
| timestamp | Request timestamp |
| model | Model name |
| prompt_tokens | Actual input tokens |
| completion_tokens | Actual output tokens |
| total_tokens | Total tokens |
| cost | Actual calculated cost |

Each successful API response is recorded in the database.

## Daily Budget Protection

The application checks projected request cost against the configured daily budget before calling the OpenAI API.

When the estimated cost exceeds the remaining budget, the application returns:

```text
HTTP 429 - Daily API budget exceeded
```

This is an estimate-based safeguard. Concurrent requests and differences between estimated and actual usage can still cause overspending.

## Error Handling

| HTTP Status | Description |
|---|---|
| 200 | Successful request |
| 400 | Invalid model or context limit exceeded |
| 401 | Invalid API key |
| 422 | Request validation failure |
| 429 | API quota, rate limit or daily budget exceeded |
| 502 | OpenAI API error |
| 503 | API connection failure |

## Testing

The project uses Pytest for automated testing.

### Run API Tests

```powershell
python -m pytest tests/test_api.py -v
```

### Run All Tests

```powershell
python -m pytest -v
```

### Test Results

Successfully executed the following tests:

```text
tests/test_api.py::test_home_endpoint PASSED
tests/test_api.py::test_successful_chat PASSED
tests/test_api.py::test_usage_saved_in_database PASSED
tests/test_api.py::test_get_usage PASSED
tests/test_api.py::test_daily_budget_exceeded PASSED
tests/test_api.py::test_invalid_model PASSED
tests/test_api.py::test_invalid_max_tokens PASSED
tests/test_api.py::test_context_limit_exceeded PASSED

===============================
8 passed, 31 warnings
===============================
```

### Testing Coverage

1. Home endpoint validation.
2. Successful mocked chat request.
3. SQLite usage logging.
4. GET `/usage` endpoint.
5. Daily budget protection.
6. Invalid model handling.
7. Invalid maximum token validation.
8. Context limit rejection.

The successful API tests use mocked OpenAI responses and do not require API credits.

The 31 warnings are dependency deprecation warnings from the installed FastAPI/Starlette testing stack. All eight tests passed.

## Limitations

- Token counts are estimates and may differ from actual API usage.
- Actual API calls require a valid OpenAI API key and available API credits.
- Model pricing must be updated when provider pricing changes.
- The daily budget check uses estimated cost and is not a guaranteed hard spending cap.
- SQLite may not be ideal for high-concurrency production workloads.
- Only configured models are supported.

## Security

- API credentials are stored in environment variables.
- `.env` is excluded from Git tracking.
- API keys should never be committed to source control.
- API errors are handled without exposing API credentials.

## Learning Outcomes

Through this project, the following concepts were implemented:

- LLM tokenization using tiktoken.
- Context window validation.
- Prompt and completion token usage.
- API cost estimation and calculation.
- SQLite database integration.
- FastAPI endpoint development.
- Daily budget validation.
- Automated testing using Pytest.
- Mocking external API responses.
- API error handling.

## Conclusion

This project demonstrates an LLM usage and cost tracking system that estimates token consumption, calculates API expenses, stores usage records, and enforces an estimated daily spending budget.

It provides practical experience with tokenization, API integration, cost monitoring, database management, and automated testing.

## Author

**Kalyana Sundar**

GitHub: [kalyanasundar66](https://github.com/kalyanasundar66)

## Repository

[Week5 Day1 SecondHalf - Task 2 - Token Counting and Cost Tracking](https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking)

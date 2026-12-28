# Token Counting and Cost Tracking

## Project Overview

A FastAPI-based application that estimates LLM input tokens, tracks actual API token usage, calculates API costs, and stores usage records in an SQLite database.

The application uses `tiktoken` to estimate token consumption before requests and compares the estimate with actual usage returned by an OpenAI-compatible API.

It supports:
- OpenAI API integration.
- Local LLM integration through Ollama.
- Token counting and context-window validation.
- Estimated and actual API cost calculation.
- SQLite usage logging.
- Daily spending budget protection.

For local testing, the application uses the Qwen 2.5 1.5B model through Ollama with an OpenAI-compatible model alias.

> Run on local qwen2.5:1.5b through Ollama; costs use gpt-4o-mini example prices.

## Objectives

- Count input tokens using `tiktoken`.
- Reject requests that exceed the configured context limit.
- Estimate API costs before making requests.
- Read actual prompt and completion tokens from API responses.
- Calculate actual costs using configured model prices.
- Compare estimated and actual token usage and costs.
- Save usage information in SQLite.
- Provide a GET `/usage` endpoint.
- Implement a daily budget limit that returns HTTP 429 when exceeded.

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
│   ├── 01-successful-chat.png
│   ├── 02-usage-summary.png
│   └── 03-openai-quota-error.png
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

## Technologies Used

- Python 3.14
- FastAPI
- OpenAI Python SDK
- Ollama
- Qwen 2.5 1.5B
- tiktoken
- SQLite
- Pydantic
- python-dotenv
- Pytest
- Uvicorn

## Architecture

1. The user submits a prompt through POST `/chat`.
2. The application estimates input tokens using `tiktoken`.
3. Estimated input and requested output tokens are checked against the configured model context limit.
4. The application estimates request cost using the configured pricing.
5. The estimated cost is checked against the remaining daily budget.
6. The request is sent to the configured OpenAI-compatible API.
7. Actual prompt and completion token usage is extracted from the response.
8. Actual cost is calculated.
9. Usage information is stored in SQLite.
10. The application returns the generated answer and usage statistics.

## Installation and Setup

### 1. Clone the Repository

```powershell
git clone https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking.git

cd Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking
```

### 2. Create a Virtual Environment

```powershell
python -m venv .venv
```

### 3. Activate the Virtual Environment

```powershell
.\.venv\Scripts\Activate.ps1
```

### 4. Install Dependencies

```powershell
pip install -r requirements.txt
```

### 5. Configure Environment Variables

Create a `.env` file in the project root.

For OpenAI API usage:

```env
OPENAI_API_KEY=your_openai_api_key
```

For local Ollama usage:

```env
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
```

Never upload your actual API credentials to GitHub.

## Local Ollama Configuration

This project was tested using Qwen 2.5 1.5B through Ollama.

### 1. Install and Start Ollama

Install Ollama for Windows and ensure its local service is running.

The default API address is:

```text
http://localhost:11434
```

### 2. Download the Model

```powershell
ollama pull qwen2.5:1.5b
```

### 3. Create an OpenAI-Compatible Model Alias

```powershell
ollama cp qwen2.5:1.5b gpt-4o-mini
```

### 4. Verify the Model

```powershell
ollama list
```

### 5. Configure the `.env` File

```env
OPENAI_API_KEY=ollama
OPENAI_BASE_URL=http://localhost:11434/v1
```

The model alias allows the existing application to send requests through the OpenAI-compatible SDK.

**Pricing clarification:** The local Qwen model does not incur OpenAI API charges. The application uses the configured `gpt-4o-mini` example pricing to demonstrate cost calculation. These figures are illustrative, not actual Ollama billing.

## Pricing Configuration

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

These are example exercise prices. Verify current provider pricing before using them for real billing estimates.

## Running the Application

Start the FastAPI server:

```powershell
uvicorn app.main:app --reload
```

Application URL:

```text
http://127.0.0.1:8000
```

Swagger documentation:

```text
http://127.0.0.1:8000/docs
```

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
  "max_tokens": 150
}
```

The response includes:

- Generated answer.
- Estimated input tokens.
- Actual input tokens.
- Actual output tokens.
- Actual total tokens.
- Token difference.
- Estimated API cost.
- Actual calculated cost.
- Cost difference.
- Daily budget information.

### 3. Usage Endpoint

**GET /usage**

Returns today's accumulated API usage.

Example response:

```json
{
  "date": "2026-12-28",
  "total_tokens": 190,
  "total_cost_usd": 0.000096,
  "total_calls": 1,
  "daily_budget_usd": 1.0,
  "remaining_budget_usd": 0.999904
}
```

The values above represent an example of the local Ollama demonstration. Results depend on the actual requests made.

## Screenshots and Demonstration

### 1. Successful Chat API Response

Demonstrates a successful POST `/chat` request through the local Ollama model.

![Successful chat API response](Screenshots/01-successful-chat.png)

### 2. Daily Usage Summary

Demonstrates the GET `/usage` endpoint returning total tokens, total cost, number of calls, and remaining daily budget.

![Daily usage summary](Screenshots/02-usage-summary.png)

### 3. OpenAI API Quota Error Handling

Demonstrates HTTP 429 handling when an OpenAI API account has insufficient credits.

![OpenAI API quota error](Screenshots/03-openai-quota-error.png)

**Note:** This last screenshot demonstrates the provider quota error, not the application's separate daily-budget protection.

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

The token estimator includes message-formatting overhead and configured model context limits.

Actual API token usage may differ from the estimate.

When running Qwen through Ollama, the difference can be larger because Qwen uses its own tokenizer, whereas `tiktoken` uses an OpenAI tokenizer.

## Cost Calculation

The application calculates API costs using the following formulas:

```text
Input Cost =
(Input Tokens / 1,000,000) × Input Price

Output Cost =
(Output Tokens / 1,000,000) × Output Price

Total Cost =
Input Cost + Output Cost
```

Actual usage is obtained from the API response:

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
| cost | Calculated cost |

Each successful API response is recorded in the database.

## Daily Budget Protection

The application checks the projected request cost against the configured daily budget before making an API request.

For example:

```json
{
  "daily_budget_usd": 0.0001
}
```

When the estimated request cost exceeds the remaining daily budget, the application returns:

```text
HTTP 429 - Daily API budget exceeded
```

After the demonstration, restore the normal budget:

```json
{
  "daily_budget_usd": 1.00
}
```

This is an estimate-based safeguard. Concurrent requests and differences between estimated and actual usage can still cause overspending.

## Error Handling

| HTTP Status | Description |
|---|---|
| 200 | Successful request |
| 400 | Invalid model or context limit exceeded |
| 401 | Invalid API credentials |
| 422 | Request validation failure |
| 429 | API quota, rate limit, or daily budget exceeded |
| 502 | Upstream API error |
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

The following tests were successfully executed:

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

The automated API tests use mocked OpenAI responses and do not require paid API credits.

The local Ollama demonstration was also used to verify a successful chat response and actual usage logging.

The 31 warnings are dependency deprecation warnings from the installed FastAPI and Starlette testing stack. All eight tests passed.

## Limitations

- Token counts are estimates and may differ from actual API usage.
- Qwen and OpenAI use different tokenization methods.
- Ollama local inference does not incur OpenAI API charges.
- The configured pricing is illustrative when using Ollama.
- Actual OpenAI API calls require valid credentials and available API credits.
- Model pricing must be updated when provider pricing changes.
- The daily budget check uses estimated cost and is not a guaranteed hard spending cap.
- SQLite may not be ideal for high-concurrency production workloads.
- Only configured models are supported.

## Security

- API credentials are stored in environment variables.
- `.env` is excluded from Git tracking.
- API keys must never be committed to source control.
- Screenshots should not expose private company information, email accounts, credentials, or personal data.
- API errors are handled without intentionally exposing API credentials.

## Learning Outcomes

Through this project, the following concepts were implemented:

- LLM tokenization using `tiktoken`.
- Context-window validation.
- Prompt and completion token usage.
- API cost estimation and calculation.
- SQLite database integration.
- FastAPI endpoint development.
- Daily budget validation.
- Automated testing using Pytest.
- Mocking external API responses.
- OpenAI-compatible local model integration.
- Ollama model configuration.
- API error handling.

## Conclusion

This project demonstrates an LLM usage and cost tracking system that estimates token consumption, calculates API expenses, stores usage records, compares estimated and actual usage, and enforces an estimated daily spending budget.

It provides practical experience with tokenization, API integration, local LLM deployment, cost monitoring, database management, and automated testing.

## Author

**Kalyana Sundar**

GitHub: [kalyanasundar66](https://github.com/kalyanasundar66)

## Repository

[Week5 Day1 SecondHalf - Task 2 - Token Counting and Cost Tracking](https://github.com/kalyanasundar66/Week5_Day1_SecondHalf-Task-2-Token-Counting-and-Cost-Tracking)

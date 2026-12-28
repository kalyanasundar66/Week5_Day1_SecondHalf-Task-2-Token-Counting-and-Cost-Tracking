
from datetime import datetime
import os
import sqlite3

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from openai import (
    OpenAI,
    RateLimitError,
    AuthenticationError,
    APIConnectionError,
    APIStatusError
)

from app.config import DAILY_BUDGET_USD
from app.token_counter import (
    count_tokens,
    MODEL_CONTEXT_LIMITS
)
from app.cost_tracker import (
    estimate_cost,
    calculate_actual_cost
)
from app.database import (
    initialize_database,
    save_usage,
    DATABASE_PATH
)


# =====================================================
# 1. ENVIRONMENT CONFIGURATION
# =====================================================

load_dotenv()

api_key = os.getenv("OPENAI_API_KEY")

# Allow application startup without an API key.
# The chat endpoint will report an error if one is missing.
client = OpenAI(api_key=api_key) if api_key else None


# =====================================================
# 2. FASTAPI APPLICATION
# =====================================================

app = FastAPI(
    title="Token Counting and Cost Tracking API",
    description="Track LLM token usage, API costs and daily budgets.",
    version="1.0.0"
)

# Initialize SQLite database
initialize_database()


# =====================================================
# 3. REQUEST MODEL
# =====================================================

class ChatRequest(BaseModel):
    message: str = Field(min_length=1)
    model: str = "gpt-4o-mini"
    max_tokens: int = Field(default=500, gt=0)


# =====================================================
# 4. GET TODAY'S USAGE
# =====================================================

def get_today_usage():
    """
    Return today's total tokens, cost and API calls.
    """

    today = datetime.now().astimezone().date().isoformat()

    connection = sqlite3.connect(DATABASE_PATH)

    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT
                COALESCE(SUM(total_tokens), 0),
                COALESCE(SUM(cost), 0),
                COUNT(*)
            FROM usage_logs
            WHERE date(timestamp, 'localtime') = ?
        """, (today,))

        result = cursor.fetchone()

    finally:
        connection.close()

    return {
        "date": today,
        "total_tokens": result[0],
        "total_cost_usd": round(result[1], 8),
        "total_calls": result[2]
    }


# =====================================================
# 5. HOME ENDPOINT
# =====================================================

@app.get("/")
def home():

    return {
        "message": "Token Counting and Cost Tracking API is running",
        "documentation": "/docs",
        "usage_endpoint": "/usage"
    }


# =====================================================
# 6. CHAT ENDPOINT
# =====================================================

@app.post("/chat")
def chat(request: ChatRequest):

    # -------------------------------------------------
    # Check API key
    # -------------------------------------------------

    if client is None:
        raise HTTPException(
            status_code=500,
            detail="OPENAI_API_KEY is missing from the .env file."
        )

    # -------------------------------------------------
    # Validate model
    # -------------------------------------------------

    if request.model not in MODEL_CONTEXT_LIMITS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported model: {request.model}"
        )

    context_limit = MODEL_CONTEXT_LIMITS[request.model]

    # -------------------------------------------------
    # Prepare messages
    # -------------------------------------------------

    messages = [
        {
            "role": "user",
            "content": request.message
        }
    ]

    # -------------------------------------------------
    # Step 1: Count estimated input tokens
    # -------------------------------------------------

    try:

        estimated_input_tokens = count_tokens(
            messages,
            request.model
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # -------------------------------------------------
    # Step 2: Validate combined context limit
    # -------------------------------------------------

    if estimated_input_tokens + request.max_tokens > context_limit:

        raise HTTPException(
            status_code=400,
            detail={
                "message": "Context limit exceeded",
                "estimated_input_tokens": estimated_input_tokens,
                "requested_output_tokens": request.max_tokens,
                "context_limit": context_limit
            }
        )

    # -------------------------------------------------
    # Step 3: Estimate API cost before request
    # -------------------------------------------------

    try:

        estimated_cost = estimate_cost(
            request.model,
            estimated_input_tokens,
            request.max_tokens
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # -------------------------------------------------
    # Step 4: Check daily budget
    # -------------------------------------------------

    today_usage = get_today_usage()

    projected_cost = (
        today_usage["total_cost_usd"] + estimated_cost
    )

    if projected_cost > DAILY_BUDGET_USD:

        raise HTTPException(
            status_code=429,
            detail={
                "message": "Daily API budget exceeded",
                "daily_budget_usd": DAILY_BUDGET_USD,
                "spent_today_usd": today_usage["total_cost_usd"],
                "estimated_request_cost_usd": round(
                    estimated_cost, 8
                ),
                "remaining_budget_usd": round(
                    max(
                        0,
                        DAILY_BUDGET_USD
                        - today_usage["total_cost_usd"]
                    ),
                    8
                )
            }
        )

    # -------------------------------------------------
    # Step 5: Call OpenAI API
    # -------------------------------------------------

    try:

        response = client.chat.completions.create(
            model=request.model,
            messages=messages,
            max_tokens=request.max_tokens,
            temperature=0.7
        )

    # Insufficient credits or API rate limit
    except RateLimitError as error:

        error_message = str(error)

        if "insufficient_quota" in error_message.lower() or \
           "credits" in error_message.lower():

            detail = (
                "OpenAI API quota exceeded or no credits remaining. "
                "Check your API billing."
            )
        else:

            detail = (
                "OpenAI API rate limit exceeded. "
                "Please try again later."
            )

        raise HTTPException(
            status_code=429,
            detail=detail
        )

    # Invalid API key
    except AuthenticationError:

        raise HTTPException(
            status_code=401,
            detail="Invalid OpenAI API key. Check your .env file."
        )

    # Connection error
    except APIConnectionError:

        raise HTTPException(
            status_code=503,
            detail="Unable to connect to OpenAI API."
        )

    # Other OpenAI API errors
    except APIStatusError as error:

        raise HTTPException(
            status_code=502,
            detail=f"OpenAI API error: {error.message}"
        )

    # Unexpected errors
    except Exception as error:

        raise HTTPException(
            status_code=500,
            detail=f"Unexpected error: {str(error)}"
        )

    # -------------------------------------------------
    # Step 6: Read actual API usage
    # -------------------------------------------------

    if response.usage is None:

        raise HTTPException(
            status_code=502,
            detail="OpenAI response did not contain usage information."
        )

    actual_input_tokens = response.usage.prompt_tokens

    actual_output_tokens = response.usage.completion_tokens

    actual_total_tokens = (
        actual_input_tokens + actual_output_tokens
    )

    # -------------------------------------------------
    # Step 7: Calculate actual cost
    # -------------------------------------------------

    actual_cost = calculate_actual_cost(
        request.model,
        actual_input_tokens,
        actual_output_tokens
    )

    # -------------------------------------------------
    # Step 8: Compare estimated and actual usage
    # -------------------------------------------------

    token_difference = (
        actual_input_tokens - estimated_input_tokens
    )

    cost_difference = actual_cost - estimated_cost

    # -------------------------------------------------
    # Step 9: Save usage in SQLite
    # -------------------------------------------------

    timestamp = datetime.now().astimezone().isoformat()

    save_usage(
        timestamp=timestamp,
        model=request.model,
        prompt_tokens=actual_input_tokens,
        completion_tokens=actual_output_tokens,
        cost=actual_cost
    )

    # -------------------------------------------------
    # Step 10: Return API response
    # -------------------------------------------------

    return {

        "model": request.model,

        "answer": response.choices[0].message.content,

        "token_usage": {

            "estimated_input_tokens": estimated_input_tokens,

            "actual_input_tokens": actual_input_tokens,

            "actual_output_tokens": actual_output_tokens,

            "actual_total_tokens": actual_total_tokens,

            "token_difference": token_difference
        },

        "cost_tracking": {

            "estimated_cost_usd": round(
                estimated_cost, 8
            ),

            "actual_cost_usd": round(
                actual_cost, 8
            ),

            "cost_difference_usd": round(
                cost_difference, 8
            )
        },

        "daily_budget": {

            "daily_budget_usd": DAILY_BUDGET_USD,

            "spent_today_usd": get_today_usage()["total_cost_usd"]
        },

        "timestamp": timestamp
    }


# =====================================================
# 7. USAGE ENDPOINT
# =====================================================

@app.get("/usage")
def usage():

    """
    Return today's total token usage and API cost.
    """

    today_usage = get_today_usage()

    return {

        "date": today_usage["date"],

        "total_tokens": today_usage["total_tokens"],

        "total_cost_usd": today_usage["total_cost_usd"],

        "total_calls": today_usage["total_calls"],

        "daily_budget_usd": DAILY_BUDGET_USD,

        "remaining_budget_usd": round(
            max(
                0,
                DAILY_BUDGET_USD
                - today_usage["total_cost_usd"]
            ),
            8
        )
    }

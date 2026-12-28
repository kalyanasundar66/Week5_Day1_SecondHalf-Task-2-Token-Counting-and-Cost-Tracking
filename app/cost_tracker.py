
from app.config import get_model_pricing


def estimate_cost(model, prompt_tokens, completion_tokens):
    """
    Estimate API cost before making the API call.
    """

    pricing = get_model_pricing(model)

    input_price = pricing["input_price_per_1m_tokens"]
    output_price = pricing["output_price_per_1m_tokens"]

    input_cost = (prompt_tokens / 1_000_000) * input_price

    output_cost = (
        completion_tokens / 1_000_000
    ) * output_price

    total_cost = input_cost + output_cost

    return total_cost


def calculate_actual_cost(model, prompt_tokens, completion_tokens):
    """
    Calculate actual API cost using API usage token counts.

    The actual token counts come from the API response.
    """

    return estimate_cost(
        model,
        prompt_tokens,
        completion_tokens
    )


if __name__ == "__main__":

    model = "gpt-4o-mini"

    # Estimated tokens before API call
    estimated_prompt_tokens = 412
    estimated_completion_tokens = 100

    estimated_cost = estimate_cost(
        model,
        estimated_prompt_tokens,
        estimated_completion_tokens
    )

    # Example actual usage returned by API
    actual_prompt_tokens = 415
    actual_completion_tokens = 100

    actual_cost = calculate_actual_cost(
        model,
        actual_prompt_tokens,
        actual_completion_tokens
    )

    print(f"Model: {model}")

    print(
        f"Estimated input tokens: "
        f"{estimated_prompt_tokens}"
    )

    print(
        f"Actual input tokens: "
        f"{actual_prompt_tokens}"
    )

    print(
        f"Estimated cost: ${estimated_cost:.8f}"
    )

    print(
        f"Actual cost: ${actual_cost:.8f}"
    )

    print(
        f"Cost difference: "
        f"${abs(actual_cost - estimated_cost):.8f}"
    )


import tiktoken


# Context limits for supported models
MODEL_CONTEXT_LIMITS = {
    "gpt-4o-mini": 128000,
    "gpt-4o": 128000,
    "gpt-4.1-mini": 1047576
}


def count_tokens(messages, model):
    """
    Count tokens in chat messages using tiktoken.

    Args:
        messages: List of chat messages.
        model: OpenAI model name.

    Returns:
        Total estimated input tokens.

    Raises:
        ValueError: If the model is unsupported or context limit exceeded.
    """

    if model not in MODEL_CONTEXT_LIMITS:
        raise ValueError(f"Unsupported model: {model}")

    try:
        encoding = tiktoken.encoding_for_model(model)
    except KeyError:
        encoding = tiktoken.get_encoding("o200k_base")

    total_tokens = 0

    for message in messages:
        # Message formatting overhead (estimate)
        total_tokens += 3

        for key, value in message.items():
            if isinstance(value, str):
                total_tokens += len(encoding.encode(value))

                if key == "name":
                    total_tokens += 1

    # Additional conversation overhead
    total_tokens += 3

    context_limit = MODEL_CONTEXT_LIMITS[model]

    if total_tokens > context_limit:
        raise ValueError(
            f"Request exceeds context limit! "
            f"Tokens: {total_tokens}, Limit: {context_limit}"
        )

    return total_tokens


if __name__ == "__main__":

    sample_messages = [
        {
            "role": "system",
            "content": "You are a helpful AI assistant."
        },
        {
            "role": "user",
            "content": "Explain token counting and cost tracking."
        }
    ]

    model = "gpt-4o-mini"

    tokens = count_tokens(sample_messages, model)

    print(f"Model: {model}")
    print(f"Estimated input tokens: {tokens}")
    print(f"Context limit: {MODEL_CONTEXT_LIMITS[model]}")
    print("Context validation: Passed")


import json
from pathlib import Path


# Project root directory
BASE_DIR = Path(__file__).resolve().parent.parent

# Pricing configuration file
PRICING_FILE = BASE_DIR / "config" / "pricing.json"


def load_pricing():
    """
    Load model pricing and daily budget from pricing.json.
    """
    if not PRICING_FILE.exists():
        raise FileNotFoundError(
            f"Pricing configuration not found: {PRICING_FILE}"
        )

    with open(PRICING_FILE, "r", encoding="utf-8") as file:
        config = json.load(file)

    return config


# Load configuration
PRICING_CONFIG = load_pricing()

# Model pricing information
MODEL_PRICES = PRICING_CONFIG["models"]

# Daily spending limit
DAILY_BUDGET_USD = PRICING_CONFIG["daily_budget_usd"]


def get_model_pricing(model: str):
    """
    Return input and output prices for a model.
    """
    if model not in MODEL_PRICES:
        raise ValueError(f"Pricing not available for model: {model}")

    return MODEL_PRICES[model]


if __name__ == "__main__":
    print("Pricing configuration loaded successfully!")

    print("\nAvailable models:")
    for model, prices in MODEL_PRICES.items():
        print(f"\nModel: {model}")
        print(f"Input price: ${prices['input_price_per_1m_tokens']}")
        print(f"Output price: ${prices['output_price_per_1m_tokens']}")

    print(f"\nDaily budget: ${DAILY_BUDGET_USD}")

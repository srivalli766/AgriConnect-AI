
from backend.services.market_service import get_market_prices


def get_market_recommendation(crop_name, location=None):
    """
    Recommend the best market based on the latest modal prices.
    """

    market_prices = get_market_prices(crop_name, location)

    if not market_prices:
        return {
            "success": False,
            "message": f"No market price data available for {crop_name}.",
            "recommendation": None
        }

    # Keep only the latest record for each market and location.
    latest_markets = {}

    for price in market_prices:
        key = (
            price["market_name"],
            price["location"]
        )

        if key not in latest_markets:
            latest_markets[key] = price

    # Ignore records without a modal price.
    valid_markets = [
        price for price in latest_markets.values()
        if price["modal_price"] is not None
    ]

    if not valid_markets:
        return {
            "success": False,
            "message": "No valid modal prices are available.",
            "recommendation": None
        }

    # Find the market with the highest modal price.
    best_market = max(
        valid_markets,
        key=lambda item: float(item["modal_price"])
    )

    return {
        "success": True,
        "message": "Market recommendation generated successfully.",
        "recommendation": {
            "crop_name": best_market["crop_name"],
            "market_name": best_market["market_name"],
            "location": best_market["location"],
            "min_price": float(best_market["min_price"])
                if best_market["min_price"] is not None else None,
            "max_price": float(best_market["max_price"])
                if best_market["max_price"] is not None else None,
            "modal_price": float(best_market["modal_price"]),
            "price_date": str(best_market["price_date"])
        }
    }

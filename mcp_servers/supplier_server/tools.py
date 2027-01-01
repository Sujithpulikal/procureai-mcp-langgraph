from database.store import quotes, rows


def compare_prices(category: str, quantity: int, budget: int = 0) -> dict:
    """Quote the shortfall for the total team quantity, given total INR budget (0 if absent)."""
    return quotes(category, quantity, budget)


def list_suppliers() -> dict:
    """List all approved vendors and how many products each sells."""
    return {
        "suppliers": rows(
            "SELECT supplier, count(*) AS products FROM products GROUP BY supplier ORDER BY supplier"
        )
    }

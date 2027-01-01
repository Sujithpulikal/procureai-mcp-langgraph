from database.store import rows


def check_stock(category: str) -> dict:
    """Return internal stock for a singular product category, or 'all'."""
    items = (
        rows("SELECT * FROM inventory ORDER BY category")
        if category == "all"
        else rows("SELECT * FROM inventory WHERE category=?", category)
    )
    return {"items": items}

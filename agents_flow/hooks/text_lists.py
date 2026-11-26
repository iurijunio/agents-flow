"""Short inline lists for hook messages: a few items, then the count of the others."""

LISTED_ITEM_CAP = 20


def short_list(values: list[str], cap: int = LISTED_ITEM_CAP) -> str:
    """At most `cap` values joined by commas, then 'and N more'; 'none' when empty."""
    if not values:
        return "none"
    rest = len(values) - cap
    return ", ".join(values[:cap]) + (f" and {rest} more" if rest > 0 else "")

def add_shortlist_items(current, update):
    """Merge snapshots, or pass {"replace": [...]} to reset the list."""
    if isinstance(update, dict):
        current, update = [], update["replace"]
    items = {}
    for item in [*(current or []), *update]:
        key = item["id"]
        if key in items:
            items[key]["quantity"] += item["quantity"]
        else:
            items[key] = item.copy()
    return list(items.values())


def remember_ids(current, incoming):
    return list(dict.fromkeys([*(current or []), *incoming]))

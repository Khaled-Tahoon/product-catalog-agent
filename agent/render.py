def product_label(row):
    return f"{row['id']} | {row['name']} | {row['code'].strip()}"


def render(data):
    status = data["status"]
    if status == "needs_clarification":
        choices = [f"{product_label(row)} | {row['hint']}" for row in data["results"]]
        return "\n".join([*choices, data["question"]])
    if status == "selected":
        return "Selected " + product_label(data["results"][0])
    if status == "details":
        row = data["product"]
        price = (
            "unpriced"
            if row["price"] is None
            else f"{row['currency']} {row['price']:.2f}/{row['uom']}"
        )
        stock = row["stock"] if row["stock"] is not None else "unknown"
        message = f"{product_label(row)}\n{price} | stock {stock}\n{row['description']}"
        if not data["eligible"]:
            message += "\nSearch for this product to select it before adding."
        return message
    if status == "batch_added":
        return (
            "Added "
            + ", ".join(f"{r['quantity']} of {r['id']}" for r in data["items"])
            + "."
        )
    if status == "added":
        item = data["item"]
        return (
            f"Added {item['quantity']} {item['uom']} of {item['name']} ({item['id']})."
        )
    if status == "shortlist":
        lines = [
            f"{r['id']} | {r['name']} | {r['quantity']} {r['uom']} | {r['currency']} {r['line_total']}"
            for r in data["items"]
        ]
        if not lines:
            return "Your shortlist is empty."
        for code, total in data["totals"].items():
            label = "Partial total" if code in data["partial_currencies"] else "Total"
            lines.append(f"{label} {code} {total}")
        if data["partial_currencies"]:
            lines.append(
                "Unpriced items excluded in " + ", ".join(data["partial_currencies"])
            )
        if data["pages"] > 1:
            lines.append(f"Page {data['page']} of {data['pages']}")
        return "\n".join(lines)
    if status == "invalid_page":
        return f"Choose a page from 1 to {data['pages']}."
    return data["message"]

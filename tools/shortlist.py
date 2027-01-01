from collections import defaultdict
from decimal import Decimal, localcontext
from typing import Annotated, Any

from langchain.tools import tool
from langchain_core.tools import InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command
from pydantic import WithJsonSchema

from services.search import index
from tools.products import reply


@tool
def add_to_shortlist(
    product_id: str,
    quantity: Annotated[Any, WithJsonSchema({"type": "integer"})],
    state: Annotated[dict, InjectedState],
    call_id: Annotated[str, InjectedToolCallId],
    additional_items: list[dict] | None = None,
) -> Command:
    """Add the selected product, or a batch of explicitly requested IDs and quantities."""
    batch = additional_items is not None
    lines = [dict(product_id=product_id, quantity=quantity), *(additional_items or [])]
    if batch and not 2 <= len(lines) <= 10:
        return reply(
            call_id,
            dict(
                status="invalid_batch",
                message="Nothing added. Include 2 to 10 lines per batch.",
            ),
        )
    selected = state.get("selected_product") or {}
    eligible = {selected.get("id")}
    if batch:
        eligible.update(state.get("confirmed_ids", []))
        eligible.update(r["id"] for r in state.get("candidates", []))
    # LangGraph checkpoints use MessagePack integers.
    quantities = {r["id"]: r["quantity"] for r in state.get("shortlist", [])}
    snapshots = []
    for position, line in enumerate(lines, 1):
        prefix = f"Nothing added. Line {position}. " if batch else ""
        qty = line.get("quantity")
        pid = line.get("product_id")
        if type(qty) is not int or not 0 < qty < 10**18:
            return reply(
                call_id,
                dict(
                    status="invalid_quantity",
                    message=prefix + "Use a positive whole number of up to 18 digits.",
                ),
            )
        if not isinstance(pid, str) or pid not in eligible:
            return reply(
                call_id,
                dict(
                    status="not_selected",
                    message=prefix + "Search and select this product first.",
                ),
            )
        quantities[pid] = quantities.get(pid, 0) + qty
        if quantities[pid] >= 2**63:
            return reply(
                call_id,
                dict(
                    status="invalid_quantity",
                    message=prefix + "Combined quantity is too large.",
                ),
            )
        row = index().catalog.details(pid)
        if not row:
            return reply(
                call_id,
                dict(
                    status="not_found",
                    message=prefix + "Product no longer available. Search again.",
                ),
            )
        item = {k: row[k] for k in ("id", "name", "price", "currency", "uom")}
        snapshots.append(dict(**item, quantity=qty))
    # Commit once. The reducer handles duplicates here and across prior turns.
    if batch:
        summary = [dict(id=r["id"], quantity=r["quantity"]) for r in snapshots]
        return reply(
            call_id,
            dict(status="batch_added", items=summary),
            shortlist=snapshots,
            confirmed_ids=[r["id"] for r in snapshots],
        )
    return reply(call_id, dict(status="added", item=snapshots[0]), shortlist=snapshots)


@tool
def get_shortlist(
    state: Annotated[dict, InjectedState], page: int = 1
) -> dict[str, Any]:
    """Show a page of shortlist items and overall currency totals."""
    items = state.get("shortlist", [])
    size = 3
    pages = max(1, (len(items) + size - 1) // size)
    if not 1 <= page <= pages:
        return dict(status="invalid_page", pages=pages)
    totals = defaultdict(Decimal)
    partial = set()
    lines = []
    with localcontext() as ctx:
        ctx.prec = 120
        for pos, item in enumerate(items):
            currency = item["currency"]
            if item["price"] is None:
                partial.add(currency)
                value = "unpriced"
            else:
                amount = Decimal(str(item["price"])) * item["quantity"]
                totals[currency] += amount
                value = f"{amount:.2f}"
            if (page - 1) * size <= pos < page * size:
                lines.append(dict(**item, line_total=value))
        return dict(
            status="shortlist",
            page=page,
            pages=pages,
            items=lines,
            totals={k: f"{v:.2f}" for k, v in sorted(totals.items())},
            partial_currencies=sorted(partial),
        )

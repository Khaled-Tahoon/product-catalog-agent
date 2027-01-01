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
) -> Command:
    """Add a positive integer quantity of the currently selected product."""
    if type(quantity) is not int or quantity <= 0 or quantity >= 10**100:
        return reply(
            call_id,
            dict(
                status="invalid_quantity",
                message="Use a positive whole number of up to 100 digits.",
            ),
        )
    selected = state.get("selected_product") or {}
    if product_id != selected.get("id"):
        return reply(
            call_id,
            dict(
                status="not_selected", message="Search and select this product first."
            ),
        )
    row = index().catalog.details(product_id)
    if not row:
        return reply(
            call_id,
            dict(
                status="not_found", message="Product no longer available. Search again."
            ),
        )
    item = {k: row[k] for k in ("id", "name", "price", "currency", "uom")}
    item["quantity"] = quantity
    return reply(call_id, dict(status="added", item=item), shortlist=[item])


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

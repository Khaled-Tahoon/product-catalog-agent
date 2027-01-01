import asyncio
import json
from typing import Annotated

from langchain.tools import tool
from langchain_core.messages import ToolMessage
from langchain_core.runnables import RunnableConfig
from langchain_core.tools import InjectedToolCallId
from langgraph.prebuilt import InjectedState
from langgraph.types import Command

from services.search import index, normalize


def reply(call_id, payload, **changes):
    content = json.dumps(payload, ensure_ascii=False)
    if len(content) > 2000:
        content = json.dumps(
            {"status": "error", "message": "Please narrow your request."}
        )
        changes = {}
    return Command(
        update=dict(messages=[ToolMessage(content, tool_call_id=call_id)], **changes)
    )


@tool
async def search_products(
    query: str, call_id: Annotated[str, InjectedToolCallId], config: RunnableConfig
) -> Command:
    """Search by product name, description or SKU. Present the exact choices and question."""
    weight = config.get("configurable", {}).get("similarity_weight", 0.85)
    rows = await asyncio.to_thread(
        lambda: index().rank(query, similarity_weight=weight)
    )
    # When a display name is shared, only ask about its actual variants.
    names = [r for r in rows if normalize(r["name"]) == normalize(query)]
    if len(names) > 1 and names[0] == rows[0]:
        rows = names
    result = {"results": rows}
    selected = None
    if not rows:
        result.update(
            status="not_found",
            message="No matches. Try a shorter name, a rating or the SKU.",
        )
    elif (
        len(names) <= 1
        and rows[0]["confidence"] >= 0.75
        and (len(rows) == 1 or rows[0]["score"] - rows[1]["score"] >= 0.15)
    ):
        selected = rows[0]
        result.update(status="selected", results=[selected])
    else:
        result.update(
            status="needs_clarification",
            question="Is this the product you want?"
            if len(rows) == 1
            else "Which product would you like? Choose by ID or description.",
        )
    return reply(
        call_id,
        result,
        confirmed_ids=[selected["id"]] if selected else [],
        selected_product=selected,
        candidates=result["results"],
    )


@tool
def get_product_details(
    product_id: str,
    state: Annotated[dict, InjectedState],
    call_id: Annotated[str, InjectedToolCallId],
) -> Command:
    """Fetch current product details. Use the ID chosen from the last search."""
    row = index().catalog.details(product_id)
    if not row:
        return reply(
            call_id,
            dict(
                status="not_found",
                message="Product not found. Check the ID or search by name.",
            ),
        )
    eligible = any(p["id"] == product_id for p in state.get("candidates", []))
    if len(row["description"]) > 900:
        row["description"] = row["description"][:897] + "..."
    changes = (
        {"selected_product": row, "confirmed_ids": [product_id]} if eligible else {}
    )
    return reply(
        call_id, dict(status="details", product=row, eligible=eligible), **changes
    )

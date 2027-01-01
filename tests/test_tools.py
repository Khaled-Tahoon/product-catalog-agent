import json
import pytest
from tools.products import search_products, get_product_details
from tools.shortlist import add_to_shortlist, get_shortlist
from state.reducers import add_shortlist_items


def test_reducer():
    a = dict(id="0090012", quantity=2)
    b = dict(id="P-0001", quantity=1)
    before = [a]
    result = add_shortlist_items(before, [a, b, a])
    assert result == [dict(a, quantity=6), b]
    assert a["quantity"] == 2
    assert add_shortlist_items(result, {"replace": [b]}) == [b]
    assert add_shortlist_items(result, {"replace": []}) == []


async def run(tool, state, **args):
    if tool != search_products:
        args["state"] = state
    cmd = await tool.ainvoke(dict(type="tool_call", id="t", name=tool.name, args=args))
    if tool == get_shortlist:
        msg = cmd
    else:
        update = cmd.update.copy()
        msg = update.pop("messages")[0]
        if "shortlist" in update:
            update["shortlist"] = add_shortlist_items(
                state.get("shortlist"), update["shortlist"]
            )
        state.update(update)
    assert msg.tool_call_id == "t" and len(msg.content) <= 2000
    return json.loads(msg.content)


async def test_provenance():
    state = {}

    async def add():
        return (await run(add_to_shortlist, state, product_id="P-0018", quantity=1))[
            "status"
        ]

    assert await add() == "not_selected"
    await run(get_product_details, state, product_id="P-0018")
    assert await add() == "not_selected"
    await run(search_products, state, query="Cable Gland PG16")
    assert await add() == "not_selected"
    await run(get_product_details, state, product_id="P-0018")
    assert await add() == "added"
    assert (await run(get_product_details, state, product_id="missing"))[
        "status"
    ] == "not_found"
    assert await add() == "added"
    for query in ["PG16", "zzzzzz"]:
        await run(search_products, state, query="CBL-GLD-PG16-BR")
        await run(search_products, state, query=query)
        assert await add() == "not_selected"
    assert state["shortlist"][0]["quantity"] == 2


@pytest.mark.parametrize("value", [0, -1, True, 1.5, "3", None])
async def test_quantity(value):
    state = {"selected_product": {"id": "P-0018"}}
    result = await run(add_to_shortlist, state, quantity=value, product_id="P-0018")
    assert result["status"] == "invalid_quantity"
    assert "shortlist" not in state


async def test_output():
    from services.search import index

    items = []
    for row in index().rows:
        result = await run(get_product_details, {}, product_id=row["id"])
        assert result["product"]["stock"] == row["stock"]
        items.append(
            {k: row[k] for k in ["id", "price", "currency", "name", "uom"]}
            | {"quantity": 10**99}
        )
    for page in range(1, 22):
        result = await run(get_shortlist, {"shortlist": items}, page=page)
        assert result["partial_currencies"] == ["MYR"]
    lines = [
        dict(id="a", price=0.1, quantity=3, currency="USD"),
        dict(id="b", price=None, quantity=2, currency="USD"),
        dict(id="c", price=3, quantity=1, currency="MYR"),
    ]
    result = await run(get_shortlist, {"shortlist": lines})
    assert result["totals"] == {"USD": "0.30", "MYR": "3.00"}
    assert result["partial_currencies"] == ["USD"]
    assert result["items"][1]["line_total"] == "unpriced"

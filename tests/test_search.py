import json
import pytest
from services.search import index
from tools.products import search_products


async def search(query):
    cmd = await search_products.ainvoke(
        dict(type="tool_call", id="s", name="search_products", args={"query": query})
    )
    msg = cmd.update["messages"][0]
    assert len(msg.content) <= 2000 and msg.tool_call_id == "s"
    return json.loads(msg.content)


@pytest.mark.parametrize(
    "query,expected",
    [("TORQMAX", "P-0043"), (" cbl-pvc-25 ", "P-0011"), ("FST-HB-M12X50", "P-0001")],
)
async def test_sku(query, expected):
    result = await search(query)
    assert result["status"] == "selected"
    assert result["results"][0]["id"] == expected


@pytest.mark.parametrize("query", ["MCB-63A-C", "SW-2G-13A", "Cable Gland PG16"])
async def test_collisions(query):
    result = await search(query)
    assert result["status"] == "needs_clarification"
    assert 2 <= len(result["results"]) <= 5
    assert result["question"]


async def test_filter():
    assert not index().rank("bolt", category="Plumbing")
    assert (await search("zzzzzzz"))["status"] == "not_found"
    assert index().rank("armoured cable 6mm")[0]["id"] == "P-0022"


async def test_shared_display_name():
    result = await search("Cable Gland PG16")
    assert {r["id"] for r in result["results"]} == {"P-0017", "P-0018"}
    assert (await search("elcb"))["question"] == "Is this the product you want?"

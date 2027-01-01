import pytest
from catalog import CatalogService, ProductNotFound
from services.catalog import Catalog


async def test_backend():
    api = CatalogService()
    assert len(api.list_categories()) == 10
    assert len(api.all_products()) == 63
    opts = dict(category="Plumbing")
    hits = api.search("bolt", **opts)
    assert hits == await api.search_async("bolt", **opts)
    assert [r["category"] for r in hits] == ["Fasteners"] * 5
    assert not api.search("bolt", limit=2, offset=100)
    legacy = CatalogService(page_mode="legacy")
    assert legacy.search("bolt", limit=2, offset=100) == hits[-1:]
    with pytest.raises(ProductNotFound):
        api.get_product("missing")


def test_snapshot():
    c = Catalog()
    assert c.details("0090012")["price"] is None
    assert c.details("P-0008")["stock"] is None
    assert c.details("P-0028")["stock"] == 0
    assert c.details("P-0011")["code"].endswith(" ")
    assert c.details("missing") is None
    c.details("P-0001").clear()
    assert c.details("P-0001") == c.rows[0]

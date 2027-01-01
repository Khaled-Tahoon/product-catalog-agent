from catalog import CatalogService, ProductNotFound


class Catalog:
    def __init__(self, backend=None):
        self.backend = backend or CatalogService()
        self.rows = tuple(dict(row) for row in self.backend.all_products())

    def details(self, product_id: str) -> dict | None:
        try:
            return dict(self.backend.get_product(product_id))
        except ProductNotFound:
            return None

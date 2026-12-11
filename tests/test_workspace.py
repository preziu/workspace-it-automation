from wsit.workspace import Workspace, _paginate


class FakeRequest:
    def __init__(self, page):
        self.page = page

    def execute(self):
        return self.page


class FakeCollection:
    """Mimics a googleapiclient resource: <method>() and <method>_next()."""

    def __init__(self, pages, items_key="items"):
        self.pages = pages
        self.items_key = items_key
        self.kwargs = None

    def _first(self, **kwargs):
        self.kwargs = kwargs
        return FakeRequest(self.pages[0])

    def _next(self, request, response):
        index = self.pages.index(response) + 1
        return FakeRequest(self.pages[index]) if index < len(self.pages) else None

    list = listForProduct = _first
    list_next = listForProduct_next = _next


def test_paginate_follows_all_pages():
    pages = [{"users": [{"id": 1}, {"id": 2}]}, {"users": [{"id": 3}]}]
    collection = FakeCollection(pages)
    assert [u["id"] for u in _paginate(collection, "users", customer="my_customer")] == [1, 2, 3]
    assert collection.kwargs == {"customer": "my_customer"}


def test_licence_assignments_use_list_for_product():
    pages = [{"items": [{"userId": "a@example.com"}]}, {"items": [{"userId": "b@example.com"}]}]
    collection = FakeCollection(pages)

    class Licensing:
        def licenseAssignments(self):
            return collection

    workspace = Workspace(directory=None, licensing=Licensing(), customer_id="C0123")
    assert [a["userId"] for a in workspace.licence_assignments()] == ["a@example.com", "b@example.com"]
    assert collection.kwargs == {"productId": "Google-Apps", "customerId": "C0123"}

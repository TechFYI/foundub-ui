"""ui.sorting: the one way a table sorts on its headers."""
from typing import Any

from django.test import RequestFactory, SimpleTestCase

from foundub_ui.sorting import table_sort

ROWS = [{'name': 'b', 'when': None}, {'name': 'a', 'when': 3}, {'name': 'c', 'when': 1}]
SORTS = {'name': 'name', 'when': 'when'}


def _sort(query: str, default: str = "-when") -> tuple[str, Any]:
    return table_sort(RequestFactory().get('/' + query), ROWS, SORTS, default=default)


class TableSortTests(SimpleTestCase):
    def test_ascending_and_descending(self) -> None:
        self.assertEqual([r['name'] for r in _sort('?sort=name')[1]], ['a', 'b', 'c'])
        self.assertEqual([r['name'] for r in _sort('?sort=-name')[1]], ['c', 'b', 'a'])

    def test_empty_values_go_last_both_ways(self) -> None:
        self.assertEqual([r['name'] for r in _sort('?sort=when')[1]], ['c', 'a', 'b'])
        self.assertEqual([r['name'] for r in _sort('?sort=-when')[1]], ['a', 'c', 'b'])

    def test_an_unknown_sort_falls_back_to_the_default(self) -> None:
        sort, rows = _sort('?sort=password')
        self.assertEqual(sort, '-when')
        self.assertEqual([r['name'] for r in rows], ['a', 'c', 'b'])

    def test_the_default_is_returned_so_its_header_shows_the_arrow(self) -> None:
        self.assertEqual(_sort('')[0], '-when')

    def test_a_callable_sorts_a_column_that_is_not_a_field(self) -> None:
        sort, rows = table_sort(RequestFactory().get('/?sort=len'), ROWS, {'len': lambda r: -ord(r['name'])})
        self.assertEqual([r['name'] for r in rows], ['c', 'b', 'a'])

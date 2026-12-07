"""Sorting a table by its column headers, on the server.

Every table sorts the same way: a click on a header (`<c-table.th field="...">`) sets
`?sort=<field>`, a second click `?sort=-<field>`, and the view orders by it. The view
names the fields a user may sort on, so a URL can never order by something else:

    from foundub_ui.sorting import table_sort

    SORTS = {'title': 'jobtitle', 'client': 'client__companyname', 'closes': 'closing_date'}

    def vacancy_list(request):
        sort, qs = table_sort(request, Item.objects.all(), SORTS, default='-closes')
        return render(request, '...', {'items': qs, 'sort': sort})

and the template passes `sort` to every header, so the column it is sorted on (the
default included) shows its arrow:

    <c-table.th field="title" :sort="sort">Job</c-table.th>

A mapping value can be a list of fields (a tie-breaker), or a callable that takes the
row and returns a key, for a column that is not a database field (a date kept as text,
a computed score). A callable sorts in Python, so the rows are a list afterwards.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable, Mapping
from typing import Any, Protocol


class RequestLike(Protocol):
    """Anything with a `GET` mapping: a request, or a stand-in for a query kept in a pipeline."""

    GET: Any


SortSpec = str | list[str] | tuple[str, ...] | Callable[[Any], Any]


def sort_param(request: RequestLike, allowed: Iterable[str], default: str = '') -> str:
    """The `sort` parameter when it names an allowed field (optionally with `-`), else default."""
    raw = (request.GET.get('sort') or '').strip()
    return raw if raw.lstrip('-') in set(allowed) else default


def order_rows(rows: Any, sort: str, mapping: Mapping[str, SortSpec]) -> Any:
    """Order a queryset or a list by `sort` (a key of `mapping`, `-` for descending).
    Empty values go last in both directions."""
    if not sort:
        return rows
    descending = sort.startswith('-')
    spec = mapping[sort.lstrip('-')]
    fields = [] if callable(spec) else ([spec] if isinstance(spec, str) else list(spec))
    if fields and hasattr(rows, 'order_by'):
        return rows.order_by(*[e for f in fields for e in _db_order(rows.model, f, descending)])
    def _fold(value: Any) -> Any:
        return value.lower() if isinstance(value, str) else value
    key: Callable[[Any], Any] = spec if callable(spec) else (lambda row: tuple(_fold(_lookup(row, f)) for f in fields))
    def blank(row: Any) -> bool:
        k = key(row)
        return k in (None, '') or (isinstance(k, tuple) and k[0] in (None, ''))
    items = list(rows)
    filled = [r for r in items if not blank(r)]
    return sorted(filled, key=key, reverse=descending) + [r for r in items if blank(r)]


def _is_text(model: Any, path: str) -> bool:
    """True when the field at `path` holds text, so it sorts without regard to case."""
    from django.db import models
    try:
        for part in path.split('__')[:-1]:
            model = model._meta.get_field(part).related_model
        return isinstance(model._meta.get_field(path.split('__')[-1]), (models.CharField, models.TextField))
    except Exception:
        return False


def _db_order(model: Any, path: str, descending: bool) -> list[Any]:
    """The ORDER BY terms for one field: empty last both ways, text by its lower case."""
    from django.db.models import Case, F, IntegerField, Q, Value, When
    from django.db.models.functions import Lower
    if not _is_text(model, path):
        return [F(path).desc(nulls_last=True) if descending else F(path).asc(nulls_last=True)]
    blank_last = Case(When(Q(**{f'{path}__isnull': True}) | Q(**{path: ''}), then=Value(1)),
                      default=Value(0), output_field=IntegerField())
    value = Lower(path)
    return [blank_last.asc(), value.desc() if descending else value.asc()]


def _lookup(row: Any, path: str) -> Any:
    value = row
    for part in path.split('__'):
        value = value.get(part) if isinstance(value, Mapping) else getattr(value, part, None)
        if value is None:
            return None
    return value


def table_sort(request: RequestLike, rows: Any, mapping: Mapping[str, SortSpec], default: str = '') -> tuple[str, Any]:
    """`(sort, rows)`: the validated sort and the rows ordered by it. Pass `sort` to the template."""
    sort = sort_param(request, mapping.keys(), default)
    return sort, order_rows(rows, sort, mapping)

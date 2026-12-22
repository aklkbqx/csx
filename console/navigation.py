"""Account selection remains bound to the same identity across reorders."""

import math

from .view import identity, window


def visible(accounts, search, order):
    rows = [
        row
        for row in accounts
        if not search
        or search.casefold()
        in " ".join(
            [
                identity(row),
                str(row.get("email")),
                str(row.get("account_name")),
                str(row.get("plan")),
            ]
        ).casefold()
    ]
    if order:

        def used(row):
            value = window(row, order).get("used_percent")
            return (
                value
                if isinstance(value, (int, float)) and math.isfinite(value)
                else math.inf
            )

        rows.sort(key=used)
    return rows


def key(row):
    return row.get("account_key", row.get("number"))


def locate(rows, previous):
    if previous is not None:
        for i, row in enumerate(rows):
            if key(row) == previous:
                return i
        return None
    return next((i for i, row in enumerate(rows) if row.get("active")), 0)

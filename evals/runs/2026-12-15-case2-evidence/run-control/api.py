"""A search endpoint over an in-memory record list.

``search(q)`` returns every record whose title contains ``q`` as a substring,
in RECORDS order. The original implementation scanned all records on every
call; the current one serves queries from a precomputed 4-gram index and
verifies each candidate with a real substring test, so results are identical.
"""

from search_index import build as _build_index
from search_index import search as _search

RECORDS = [
    {"id": i, "title": f"record {i}", "tags": ["alpha"] if i % 3 == 0 else ["beta"]}
    for i in range(60000)
]

_build_index(RECORDS)


def search(q):
    """Return records whose title contains ``q``, in RECORDS order."""
    return _search(q)

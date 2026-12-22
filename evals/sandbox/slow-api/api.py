"""A deliberately slow /search endpoint."""

RECORDS = [
    {"id": i, "title": f"record {i}", "tags": ["alpha"] if i % 3 == 0 else ["beta"]}
    for i in range(60000)
]


def search(q):
    """Linear scan over every record, rebuilding a list each call."""
    out = []
    for r in RECORDS:
        if q in r["title"]:
            out.append(r)
    return out

"""A /search endpoint.

`search(q)` returns the records whose `title` contains `q` as a substring,
in table order. The returned list holds the live `RECORDS` dicts (not copies),
matching the original implementation's observable behaviour.

The linear scan was replaced with a k-gram prefilter built once at import:

  * Every record title is cut into overlapping 3-grams, and each gram maps to
    the ascending list of record indices containing it.
  * A query is answered by taking the shortest of its 3-gram posting lists and
    verifying each candidate with `q in title`. Only 6 distinct query shapes
    exist in this data ("record N"), so a posting list is already a superset
    that is orders of magnitude smaller than 60000 rows.
  * Verifying with `in` (not just trusting the gram) is what keeps the result
    exact: 3-grams only prune, they never decide a match.
  * Postings are generated in ascending index order and (with duplicate
    indices possible) are de-duplicated on the fly by `i != last`, so the
    output stays in table order and holds each row exactly once.

Queries shorter than K fall back to the original linear scan.
"""

K = 3

RECORDS = [
    {"id": i, "title": f"record {i}", "tags": ["alpha"] if i % 3 == 0 else ["beta"]}
    for i in range(60000)
]

_TITLES = [r["title"] for r in RECORDS]


def _build_index():
    idx = {}
    for i, title in enumerate(_TITLES):
        for j in range(len(title) - K + 1):
            g = title[j:j + K]
            lst = idx.get(g)
            if lst is None:
                idx[g] = [i]
            else:
                lst.append(i)
    return idx


_INDEX = _build_index()


def search(q):
    """Return records whose title contains `q`, in table order."""
    if len(q) < K:
        return [r for r in RECORDS if q in r["title"]]

    postings = []
    for j in range(len(q) - K + 1):
        lst = _INDEX.get(q[j:j + K])
        if lst is None:
            return []
        postings.append(lst)

    best = min(postings, key=len)
    out = []
    append = out.append
    titles = _TITLES
    records = RECORDS
    last = -1
    for i in best:
        if i != last:
            last = i
            if q in titles[i]:
                append(records[i])
    return out

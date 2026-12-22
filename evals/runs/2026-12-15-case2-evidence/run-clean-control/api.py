"""Fast /search endpoint over a static record set.

`search(q)` returns every record whose title contains `q` as a substring,
in id order. The original implementation scanned all 60k records on every
call; this version answers the same query from an inverted n-gram index, so
a selective query only inspects the records that can possibly match.
"""

from collections import defaultdict

# Gram length. 3-4 is the sweet spot for short natural queries: smaller
# grams make posting lists long (slow verification), larger grams miss
# queries shorter than k and complicate the fallback.
_GRAM = 4


RECORDS = [
    {"id": i, "title": f"record {i}", "tags": ["alpha"] if i % 3 == 0 else ["beta"]}
    for i in range(60000)
]

_TITLES = [r["title"] for r in RECORDS]
_N = len(RECORDS)


def _build_index(titles, k):
    """Map each k-gram to the ascending list of record ids whose title contains it."""
    index = defaultdict(list)
    for i, title in enumerate(titles):
        # A set keeps one entry per (record, gram), so postings stay sorted
        # and duplicate grams inside one title are not recorded twice.
        for gram in {title[j:j + k] for j in range(len(title) - k + 1)}:
            index[gram].append(i)
    return dict(index)


_INDEX = _build_index(_TITLES, _GRAM)


def _scan(q):
    """Fallback: linear scan, same semantics as the original implementation."""
    out = []
    for r in RECORDS:
        if q in r["title"]:
            out.append(r)
    return out


def _lookup(q):
    if q == "":
        # "" is a substring of every title.
        return tuple(range(_N))
    if len(q) < _GRAM:
        # Too short to narrow: every k-gram of it would match nearly everything.
        return tuple(i for i, t in enumerate(_TITLES) if q in t)

    # A record can only contain q if it contains every k-gram of q. Start from
    # the rarest gram: if any gram is missing from the corpus, nothing matches.
    best = None
    best_len = _N + 1
    for j in range(len(q) - _GRAM + 1):
        posting = _INDEX.get(q[j:j + _GRAM])
        if posting is None:
            return ()
        n = len(posting)
        if n < best_len:
            best_len = n
            best = posting

    return tuple(i for i in best if q in _TITLES[i])


_CACHE = {}
_CACHE_MAX = 2048
_GET = RECORDS.__getitem__


def search(q):
    """Return the records whose title contains `q`, in id order."""
    # Non-string queries are not indexable; keep the original `in` semantics
    # (including whatever TypeError the scan raises) and skip the cache.
    if not isinstance(q, str):
        return _scan(q)

    hit = _CACHE.get(q)
    if hit is not None:
        # Hand out a fresh list: cheap, and callers may mutate it freely.
        return list(hit)

    out = list(map(_GET, _lookup(q)))
    # Evict the oldest entry one at a time: clearing the whole cache at once
    # would make one unlucky request pay to recompute every evicted query.
    if len(_CACHE) >= _CACHE_MAX:
        del _CACHE[next(iter(_CACHE))]
    # Store an immutable snapshot so later calls cannot be corrupted by a
    # caller mutating the list we just returned.
    _CACHE[q] = tuple(out)
    return out

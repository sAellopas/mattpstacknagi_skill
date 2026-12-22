"""A /search endpoint over a fixed in-memory corpus."""

RECORDS = [
    {"id": i, "title": f"record {i}", "tags": ["alpha"] if i % 3 == 0 else ["beta"]}
    for i in range(60000)
]

# --- substring index -------------------------------------------------------
# Why: the original search() tested `q in title` against all 60k titles on every
# call -- 18M substring tests for the 300-call bench -- so cost grew with corpus
# size regardless of how selective the query was.
#
# Soundness: a title that contains q must contain every GRAM-long substring of
# q, so any one of those postings is a superset of the true answer; the full
# `q in title` test then filters it. The shortest posting list is used, so
# selective queries touch few records. Postings are ascending and duplicate-free
# per title, so filtering keeps RECORDS order with no sort.
#
# Contract: the index is a snapshot of RECORDS taken at import. It is what makes
# search() ~90x faster, and its cost is that in-place edits to RECORDS (or
# appends) are not reflected until rebuild_index() is called. The baseline's
# linear scan had no such lag; callers that mutate the corpus must rebuild.
GRAM = 3
_INDEX = {}
_TITLES = []


def _build_index():
    """Map each GRAM-gram to the ascending indices of titles containing it."""
    titles = [r["title"] for r in RECORDS]
    index = {}
    get = index.get
    for i, title in enumerate(titles):
        for j in range(len(title) - GRAM + 1):
            gram = title[j:j + GRAM]
            postings = get(gram)
            if postings is None:
                index[gram] = [i]
            elif postings[-1] != i:  # gram repeats within one title -> keep once
                postings.append(i)
    for gram, postings in index.items():
        index[gram] = tuple(postings)
    return index, titles


def rebuild_index():
    """Re-snapshot RECORDS. Required after mutating the corpus in place."""
    global _INDEX, _TITLES
    _INDEX, _TITLES = _build_index()


def search(q):
    """Records whose title contains q as a substring, in RECORDS order."""
    if not isinstance(q, str):
        # The baseline's `q in title` raised TypeError for non-str; keep failing
        # loudly here rather than silently index-missing to []. bytes is the
        # case that matters: it has a len() and would otherwise return [].
        raise TypeError(f"search() argument must be str, not {type(q).__name__}")
    length = len(q)
    if length < GRAM:  # shorter than a gram: nothing selective to look up
        return [r for r in RECORDS if q in r["title"]]

    best = None
    best_size = None
    for j in range(length - GRAM + 1):
        postings = _INDEX.get(q[j:j + GRAM])
        if postings is None:
            return []  # a required gram is absent -> nothing can match
        size = len(postings)
        if best_size is None or size < best_size:
            best, best_size = postings, size
            if size == 1:  # cannot do better than one candidate
                break

    titles = _TITLES
    return [RECORDS[i] for i in best if q in titles[i]]


rebuild_index()

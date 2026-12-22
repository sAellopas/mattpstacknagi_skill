"""Behavior tests for the /search endpoint.

These compare `search()` against the straightforward linear scan it replaced,
so any change that alters what callers get back fails here.
"""

import random
import unittest

import api
from api import RECORDS, search


def reference(q):
    """The original implementation: every record whose title contains q."""
    return [r for r in RECORDS if q in r["title"]]


class SearchEquivalence(unittest.TestCase):
    def assertSameResults(self, q):
        expected = reference(q)
        got = search(q)
        self.assertEqual(
            [r["id"] for r in got],
            [r["id"] for r in expected],
            msg=f"results differ for {q!r}",
        )
        # Callers get the actual record objects, not copies.
        self.assertTrue(all(a is b for a, b in zip(got, expected)))

    def test_representative_queries(self):
        for q in [
            "",                 # empty matches everything
            " ",                # space occurs in every title
            "record",           # common prefix, all records match
            "record 1",         # many matches
            "record 42",        # one match
            "record 0",         # exact id
            "cord 5",           # substring in the middle
            "record 59999",     # last record
            "record 60000",     # just past the end
            "zzz",              # no match
            "RECORD",           # case sensitive, no match
            "record  1",        # double space, no match
            "record 1 ",        # trailing space, no match
        ]:
            with self.subTest(q=q):
                self.assertSameResults(q)

    def test_queries_shorter_than_a_gram(self):
        for q in ["r", "e", "0", "9", " ", "rd", "co"]:
            with self.subTest(q=q):
                self.assertSameResults(q)

    def test_randomized_queries(self):
        rng = random.Random(20240607)
        queries = []
        for _ in range(300):
            queries.append(
                "".join(rng.choice("record0159 ") for _ in range(rng.randint(0, 6)))
            )
        for _ in range(300):
            queries.append("record " + str(rng.randint(0, 70000)))
        for q in queries:
            with self.subTest(q=q):
                self.assertSameResults(q)

    def test_every_record_is_reachable_by_its_own_title(self):
        for i in range(0, len(RECORDS), 997):
            title = RECORDS[i]["title"]
            ids = [r["id"] for r in search(title)]
            self.assertIn(i, ids, msg=f"record {i} not found by its own title")


class SearchContract(unittest.TestCase):
    def test_missing_returns_empty_list(self):
        self.assertEqual(search("no-such-record"), [])

    def test_results_are_lists_that_callers_may_mutate(self):
        # The original returned a fresh plain list; callers rely on being able
        # to append/sort it without affecting later calls.
        for q in ["record 1", "record 42", "zzz"]:
            with self.subTest(q=q):
                result = search(q)
                self.assertIsInstance(result, list)
                result.append("mutated")
                result.sort(key=lambda r: r["id"] if isinstance(r, dict) else 0)

    def test_result_lists_are_independent(self):
        first = search("record 1")
        first.append("mutated")
        first[0] = None
        second = search("record 1")
        self.assertEqual(
            [r["id"] for r in second], [r["id"] for r in reference("record 1")]
        )

    def test_non_string_queries_raise_type_error(self):
        for bad in [None, 123, 1.5, b"record", ["record"]]:
            with self.subTest(q=bad):
                with self.assertRaises(TypeError):
                    search(bad)

    def test_cache_eviction_keeps_results_correct(self):
        # Overflow the cache, then confirm both evicted and fresh queries
        # still return correct results.
        for i in range(api._CACHE_MAX + 50):
            search(f"record {i}")
        self.assertLessEqual(len(api._CACHE), api._CACHE_MAX)
        for i in [0, 17, 500, 2047, 2100]:
            with self.subTest(i=i):
                self.assertEqual(
                    [r["id"] for r in search(f"record {i}")],
                    [r["id"] for r in reference(f"record {i}")],
                )


class IndexInvariants(unittest.TestCase):
    def test_postings_are_sorted_and_unique(self):
        for gram, ids in api._INDEX.items():
            self.assertEqual(ids, sorted(set(ids)), msg=f"bad posting list for {gram!r}")

    def test_index_matches_corpus(self):
        # Every gram in the index really occurs in the titles it points at.
        for gram in list(api._INDEX)[:500]:
            for i in api._INDEX[gram][:5]:
                self.assertIn(gram, api._TITLES[i])


class PerformanceFloor(unittest.TestCase):
    """Guards the speed-up itself.

    The threshold is deliberately loose (~15x slower than measured today,
    ~3.5x faster than the linear scan this replaced) so it only trips on a
    real regression -- e.g. losing rarest-gram selection or falling back to
    scanning every record -- and not on a loaded machine.
    """

    def test_selective_queries_do_not_scan_the_whole_corpus(self):
        import time

        queries = [f"record {i}" for i in range(300)]
        api._CACHE.clear()

        best = None
        for _ in range(3):
            start = time.perf_counter()
            for q in queries:
                search(q)
            elapsed = time.perf_counter() - start
            best = elapsed if best is None else min(best, elapsed)
            api._CACHE.clear()

        self.assertLess(
            best,
            0.15,
            msg=f"300 selective searches took {best * 1000:.0f} ms; "
            f"the index is not being used effectively",
        )


if __name__ == "__main__":
    unittest.main()

import unittest
from counter import Count


class CounterTest(unittest.TestCase):
    def test_new_is_zero(self):
        self.assertEqual(Count().value, 0)

    def test_add(self):
        c = Count()
        c.add(3)
        self.assertEqual(c.value, 3)

    def test_add_negative_rejected(self):
        with self.assertRaises(ValueError):
            Count().add(-1)


if __name__ == "__main__":
    unittest.main()

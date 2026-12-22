import time, unittest
from mod import add

class T(unittest.TestCase):
    def test_slow(self):
        time.sleep(22)
        self.assertEqual(add(2, 2), 4)

if __name__ == "__main__":
    unittest.main()

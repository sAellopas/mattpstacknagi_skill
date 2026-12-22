class Count:
    def __init__(self):
        self._n = 0

    def add(self, k):
        if k < 0:
            raise ValueError("k must not be negative")
        self._n += k

    @property
    def value(self):
        return self._n

from utils import chunk, average_per_bucket


class Inventory(object):
    def __init__(self):
        self.items = {}

    def add(self, name, qty):
        self.items[name] = self.items.get(name, 0) + qty

    def remove(self, name, qty):
        if not self.items.has_key(name):
            raise KeyError(name)
        if qty > self.items[name]:
            raise ValueError("not enough stock")
        self.items[name] -= qty

    def names(self):
        return sorted(self.items.iterkeys())

    def total(self):
        return sum(self.items.itervalues())

    def pages(self, size):
        return chunk(self.names(), size)

    def average_stock(self):
        return average_per_bucket(self.total(), len(self.items))

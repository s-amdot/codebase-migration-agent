import pytest

from inventory import Inventory


def make():
    inv = Inventory()
    inv.add("apple", 5)
    inv.add("pear", 2)
    inv.add("fig", 4)
    return inv


def test_names_and_total():
    inv = make()
    assert inv.names() == ["apple", "fig", "pear"]
    assert inv.total() == 11


def test_remove():
    inv = make()
    inv.remove("apple", 3)
    assert inv.items["apple"] == 2
    with pytest.raises(ValueError):
        inv.remove("apple", 10)
    with pytest.raises(KeyError):
        inv.remove("kiwi", 1)


def test_pages():
    assert make().pages(2) == [["apple", "fig"], ["pear"]]


def test_average_stock_floors():
    assert make().average_stock() == 3  # 11 // 3

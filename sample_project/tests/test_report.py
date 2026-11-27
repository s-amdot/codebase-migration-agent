from inventory import Inventory
from report import format_report, print_report, to_unicode


def make():
    inv = Inventory()
    inv.add("apple", 5)
    inv.add("pear", 2)
    return inv


def test_format_report():
    text = format_report(make())
    assert text.splitlines()[0] == "INVENTORY REPORT"
    assert "apple" in text and "Total: 7" in text


def test_print_report(capsys):
    print_report(make())
    assert "Total: 7" in capsys.readouterr().out


def test_to_unicode():
    assert to_unicode(b"caf\xc3\xa9") == "caf\u00e9"
    assert to_unicode(5) == "5"

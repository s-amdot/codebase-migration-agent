from inventory import Inventory


def format_report(inv):
    lines = ["INVENTORY REPORT"]
    for name, qty in sorted(inv.items.iteritems()):
        lines.append("%-10s %3d" % (name, qty))
    lines.append("Total: %d" % inv.total())
    return "\n".join(lines)


def print_report(inv):
    print format_report(inv)


def to_unicode(value):
    if isinstance(value, str):
        return value.decode("utf-8")
    return unicode(value)

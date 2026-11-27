def chunk(items, size):
    result = []
    for i in xrange(0, len(items), size):
        result.append(items[i:i + size])
    return result


def word_count(text):
    counts = {}
    for word in text.lower().split():
        if counts.has_key(word):
            counts[word] += 1
        else:
            counts[word] = 1
    return counts


def average_per_bucket(total, buckets):
    return total / buckets


def parse_int(value):
    try:
        return int(value)
    except ValueError, e:
        print "bad value: %s" % value
        return None

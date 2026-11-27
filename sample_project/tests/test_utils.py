from utils import average_per_bucket, chunk, parse_int, word_count


def test_chunk():
    assert chunk([1, 2, 3, 4, 5], 2) == [[1, 2], [3, 4], [5]]


def test_word_count():
    assert word_count("a b A") == {"a": 2, "b": 1}


def test_average_per_bucket_floors():
    # original Python 2 behavior: integer division
    assert average_per_bucket(7, 2) == 3


def test_parse_int():
    assert parse_int("12") == 12
    assert parse_int("x") is None

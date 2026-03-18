# tests/test_sanitize.py
import sys
sys.path.insert(0, ".")
from convert import sanitize_filename


def test_clean_title_unchanged():
    assert sanitize_filename("My Note", set()) == "My Note"


def test_invalid_chars_replaced():
    assert sanitize_filename('Note: "hello" / world', set()) == "Note- -hello- - world"


def test_consecutive_dashes_collapsed():
    assert sanitize_filename("???", set()) == "Untitled"


def test_leading_trailing_stripped():
    assert sanitize_filename("-Note-", set()) == "Note"


def test_empty_result_falls_back_to_untitled():
    assert sanitize_filename("???", set()) == "Untitled"


def test_truncated_to_200_chars():
    long = "A" * 300
    result = sanitize_filename(long, set())
    assert len(result) == 200


def test_collision_appends_suffix():
    used = {"My Note"}
    assert sanitize_filename("My Note", used) == "My Note-2"


def test_collision_increments():
    used = {"My Note", "My Note-2"}
    assert sanitize_filename("My Note", used) == "My Note-3"


def test_null_bytes_replaced():
    assert sanitize_filename("Note\x00title", set()) == "Note-title"

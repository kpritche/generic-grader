import pytest
from openpyxl import Workbook

from generic_grader.excel._insertion import describe_insertion, find_insertion

FIRST = (417, 938, 256, 871, 604)
SECOND = (31, 77, 12, 58, 90)
TARGET = [(2, 5)]  # E2


def sheet(**columns):
    """Return a worksheet holding each named column's values from row 1 down."""

    worksheet = Workbook().active
    for letter, values in columns.items():
        for row, value in enumerate(values, start=1):
            worksheet[f"{letter}{row}"] = value
    return worksheet


def test_unmoved_sheet_has_no_insertion():
    reference = sheet(A=FIRST, E=(None, 5))
    assert find_insertion(reference, sheet(A=FIRST, E=(None, 6)), TARGET) == (0, 0)


def test_inserted_column():
    reference = sheet(A=FIRST, B=SECOND, E=(None, 5))
    submission = sheet(B=FIRST, C=SECOND, F=(None, 5))
    assert find_insertion(reference, submission, TARGET) == (0, 1)


def test_columns_that_traded_places_disagree():
    reference = sheet(A=FIRST, B=SECOND, E=(None, 5))
    submission = sheet(A=SECOND, B=FIRST, F=(None, 5))
    assert find_insertion(reference, submission, TARGET) is None


def test_target_is_in_place_when_something_past_it_is():
    """An insertion ahead of the target would have moved column G as well."""

    reference = sheet(A=FIRST, E=(None, 5), G=SECOND)
    submission = sheet(B=FIRST, F=(None, 5), G=SECOND)
    assert find_insertion(reference, submission, TARGET) == (0, 0)


def test_repeated_values_are_not_evidence():
    """A column that reads the same one row down says nothing about position."""

    reference = sheet(A=("on",) * 5, E=(None, 5))
    submission = sheet(A=("off",) + ("on",) * 5, E=(None, None, 5))
    assert find_insertion(reference, submission, TARGET) is None


def test_whole_column_formatting_does_not_slow_the_search():
    """Only cells the file contains are read, however tall the sheet is."""

    reference = sheet(A=FIRST, E=(None, 5))
    submission = sheet(B=FIRST, F=(None, 5))
    submission["Z1048576"].number_format = "0.00"
    assert find_insertion(reference, submission, TARGET) == (0, 1)
    assert len(submission._cells) < 20


@pytest.mark.parametrize(
    "offset, expected",
    [
        ((1, 0), "1 inserted row"),
        ((3, 0), "3 inserted rows"),
        ((0, 1), "1 inserted column"),
        ((0, 2), "2 inserted columns"),
    ],
)
def test_describe_insertion(offset, expected):
    assert describe_insertion(offset) == expected

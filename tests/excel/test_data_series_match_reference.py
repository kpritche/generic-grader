import unittest

import pytest
from openpyxl import Workbook
from openpyxl.utils.cell import coordinate_to_tuple, get_column_letter
from openpyxl.worksheet.formula import ArrayFormula

from generic_grader.excel._workbook import formulas_lack_cached_values
from generic_grader.excel.data_series_match_reference import build
from generic_grader.utils.options import Options


def write_workbook(path, sheet_name="Sheet1", cells=None):
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    for cell, value in (cells or {}).items():
        worksheet[cell] = value
    workbook.save(path)


@pytest.fixture()
def built_class():
    return build(
        Options(
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )


@pytest.fixture()
def built_instance(built_class):
    return built_class()


def test_build_class(built_class):
    assert issubclass(built_class, unittest.TestCase)


def test_build_class_name(built_class):
    assert built_class.__name__ == "TestDataSeriesMatchReference"


def test_instance_has_test_method(built_instance):
    assert hasattr(built_instance, "test_data_series_match_reference_0")


def test_doc_func_same_range_default(built_instance):
    # Relocation is on by default, so the title must not promise a
    # same-cell requirement.
    assert (
        built_instance.test_data_series_match_reference_0.__doc__
        == "Check that the data series in range A2:A5 on sheet `<first worksheet>` exactly matches the reference values."
    )


def test_doc_func_same_range_strict():
    built_class = build(
        Options(
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            series_allow_relocation=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class()

    assert (
        built_instance.test_data_series_match_reference_0.__doc__
        == "Check that the data series in range A2:A5 on sheet `<first worksheet>` exactly matches the reference values at the same cell locations."
    )


def test_doc_func_search_mode():
    built_class = build(
        Options(
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            range_matches_reference=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class()

    assert (
        built_instance.test_data_series_match_reference_0.__doc__
        == "Check that the data series in range A2:A5 on sheet `<first worksheet>` exactly matches somewhere in the submission workbook."
    )


def test_passing_same_range_case(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_failing_same_range_case(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 999, "A5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "did not meet the expected" in str(exc_info.value)
    assert test_method.__score__ == 0


def test_passing_search_mode_relocated_case(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"D2": 10, "D3": 20, "D4": 30, "D5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            range_matches_reference=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_passing_search_mode_ratio_case(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"D2": 10, "D3": 20, "D4": 999, "D5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            ratio=0.75,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            range_matches_reference=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_failing_search_mode_exact_case(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"D2": 10, "D3": 20, "D4": 999, "D5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            range_matches_reference=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "No exact data series match" in str(exc_info.value)
    assert test_method.__score__ == 0


def test_first_worksheet_default_sheet_fallback(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        sheet_name="Grades",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        sheet_name="Grades",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


# ---------------------------------------------------------------------------
# `series_require_formulas` formula-detection gate: ordinary formula, array
# formula, plain value, and empty cell -- for BOTH the range_matches_reference
# branch (cell-by-cell) and the search-anywhere branch. Array-formula cells
# hold an openpyxl `ArrayFormula` object rather than a `str`, so a naive
# `isinstance(value, str)` check reports a legitimate array formula as "not
# a formula" -- this is the bug these tests pin down.
#
# Note: openpyxl-authored fixtures never carry a *cached* value for a
# formula cell (there's no calc engine involved), so a formula cell's
# `data_only` read is always None. The value-match `ratio` check and the
# formula-existence check are independent gates in the source, so the
# formula-passing tests below set `ratio=0.0` to isolate the formula gate
# from the (here, unrepresentable) value-match gate; the failing tests use
# values that already satisfy the default ratio so the formula gate is what
# trips the failure.
# ---------------------------------------------------------------------------


def test_require_formulas_same_range_ordinary_formula_passes(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})
    write_workbook(fix_syspath / "submission.xlsx", cells={"A2": "=1+1"})

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_require_formulas_same_range_array_formula_passes(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet1"
    worksheet["A2"] = ArrayFormula("A2", "=MODE.MULT(B1:B10)")
    workbook.save(fix_syspath / "submission.xlsx")

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_require_formulas_same_range_plain_value_fails(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})
    write_workbook(fix_syspath / "submission.xlsx", cells={"A2": 10})

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "must contain a formula" in str(exc_info.value)
    assert test_method.__score__ == 0


def test_require_formulas_same_range_empty_cell_fails(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={})
    write_workbook(fix_syspath / "submission.xlsx", cells={})

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "must contain a formula" in str(exc_info.value)
    assert test_method.__score__ == 0


def test_require_formulas_search_mode_ordinary_formula_passes(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})
    write_workbook(fix_syspath / "submission.xlsx", cells={"A1": "=1+1"})

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            range_matches_reference=False,
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_require_formulas_search_mode_array_formula_passes(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet1"
    worksheet["A1"] = ArrayFormula("A1", "=MODE.MULT(B1:B10)")
    workbook.save(fix_syspath / "submission.xlsx")

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            range_matches_reference=False,
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_require_formulas_search_mode_plain_value_fails(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})
    write_workbook(fix_syspath / "submission.xlsx", cells={"A1": 42})

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            range_matches_reference=False,
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "is not a formula cell" in str(exc_info.value)
    assert test_method.__score__ == 0


def test_require_formulas_search_mode_empty_cell_fails(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10})
    # A1 stays empty; B1 anchors sheet dimensions so the search space isn't
    # empty, while A1 (the first, and therefore best-scoring-tie-breaking,
    # length-1 candidate window) remains unfilled.
    write_workbook(fix_syspath / "submission.xlsx", cells={"B1": "unrelated"})

    built_class = build(
        Options(
            weight=1,
            ratio=0.0,
            required_files=("submission.xlsx",),
            entries=("A2", "A2"),
            range_matches_reference=False,
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    assert "is not a formula cell" in str(exc_info.value)
    assert test_method.__score__ == 0


# ---------------------------------------------------------------------------
# Relocation fallback (same-location branch): when the expected window fails,
# an intact series found elsewhere on the sheet (same orientation, length >= 3)
# earns credit under the same formula requirement.  Common cause: an inserted
# or deleted row shifting an otherwise-correct block off its template cells.
#
# openpyxl cannot write a cached result next to a formula, so fixtures that
# need a formula cell with a value (the shape a desktop Excel save produces)
# inject the `<v>` element into the sheet XML after saving.
# ---------------------------------------------------------------------------


def write_workbook_with_cached_formulas(path, cells=None, cached=None):
    """Write a workbook where *cached* maps cell -> (formula, cached_value)."""

    import re
    import zipfile

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = "Sheet1"
    for cell, value in (cells or {}).items():
        worksheet[cell] = value
    for cell, (formula, _value) in (cached or {}).items():
        worksheet[cell] = formula
    workbook.save(path)

    with zipfile.ZipFile(path) as archive:
        entries = {name: archive.read(name) for name in archive.namelist()}

    sheet_xml = entries["xl/worksheets/sheet1.xml"].decode()
    for cell, (_formula, value) in (cached or {}).items():
        # Excel marks a formula whose result is text as a string cell, which
        # is all that tells an empty result from a missing one.
        kind = ' t="str"' if isinstance(value, str) else ""
        pattern = rf'(<c r="{cell}"[^>]*)>(<f>[^<]*</f>)(?:<v ?/>|<v></v>)?'
        sheet_xml, count = re.subn(
            pattern, rf"\g<1>{kind}>\g<2><v>{value}</v>", sheet_xml
        )
        assert count == 1, f"could not inject cached value for {cell}"
    entries["xl/worksheets/sheet1.xml"] = sheet_xml.encode()

    with zipfile.ZipFile(path, "w") as archive:
        for name, data in entries.items():
            archive.writestr(name, data)


def test_relocated_series_passes(fix_syspath):
    # Row-shifted submission: the whole block sits one row low.
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20, "A5": 30, "A6": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_relocated_series_with_formulas_passes(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cached={
            "A3": ("=5+5", 10),
            "A4": ("=10+10", 20),
            "A5": ("=15+15", 30),
            "A6": ("=20+20", 40),
        },
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_relocation_prefers_formula_window(fix_syspath):
    # The series values appear twice: a typed copy in column A (scanned
    # first) and a formula-backed copy in column C.  The formula copy must
    # win even though the typed copy is found earlier.
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20, "A5": 30, "A6": 40},
        cached={
            "C2": ("=5+5", 10),
            "C3": ("=10+10", 20),
            "C4": ("=15+15", 30),
            "C5": ("=20+20", 40),
        },
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_relocation_found_typed_copy_fails_with_location(fix_syspath):
    # The only relocated copy is typed numbers; with formulas required the
    # check still fails, and the message names where the values were found.
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20, "A5": 30, "A6": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            series_require_formulas=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = str(exc_info.value)
    assert "did not meet the expected" in message
    assert "A matching series was found at `A3:A6`" in message
    assert "must contain a formula" in message
    assert test_method.__score__ == 0


def test_relocation_partial_match_names_closest_window(fix_syspath):
    # No window fully matches; the failure message points at the closest one.
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20, "A5": 999, "A6": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "did not meet the expected" in message
    assert "The closest match found was at `A3:A6` (ratio 0.75)" in message
    assert "inserted or deleted rows" in message
    assert test_method.__score__ == 0


def test_relocation_disabled_restores_strict_behavior(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20, "A5": 30, "A6": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            series_allow_relocation=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = str(exc_info.value)
    assert "did not meet the expected" in message
    assert "closest match" not in message
    assert "matching series" not in message
    assert test_method.__score__ == 0


def test_relocation_skipped_below_minimum_length(fix_syspath):
    # A two-value series matches elsewhere too easily to mean anything, so
    # relocation never applies to it.
    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A3": 10, "A4": 20},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A3"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = str(exc_info.value)
    assert "did not meet the expected" in message
    assert "closest match" not in message
    assert test_method.__score__ == 0


def test_case_renamed_sheet_still_passes(fix_syspath):
    """Renaming "Beam Data" to "Beam data" does not fail the check."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        sheet_name="Beam Data",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        sheet_name="Beam data",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            sheet="Beam Data",
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


def test_missing_sheet_gives_a_hint_not_a_traceback(fix_syspath):
    """A deleted sheet is reported as a graded failure with a hint."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        sheet_name="Beam Data",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        sheet_name="Summary",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            sheet="Beam Data",
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "`Beam Data`" in message
    assert "`Summary`" in message
    assert "does not exist" not in message
    assert test_method.__score__ == 0


# ---------------------------------------------------------------------------
# Uncached formula results: a workbook saved by an editor that does not write
# the values its formulas produce reads as empty in every data check.
# ---------------------------------------------------------------------------


def write_workbook_without_cached_values(path, cells=None, sheet_name="Sheet1"):
    """Write a workbook whose formulas carry no cached results.

    openpyxl has no calculation engine, so a workbook it writes never
    holds a formula result.  That is exactly the state a workbook saved
    by Google Sheets, Numbers, or an online editor arrives in.
    """

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = sheet_name
    for cell, formula in (cells or {}).items():
        worksheet[cell] = formula
    workbook.save(path)


def test_uncached_formula_results_are_named_as_the_cause(fix_syspath):
    """Formulas with no cached results get their own message."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_without_cached_values(
        fix_syspath / "submission.xlsx",
        cells={"A2": "=5+5", "A3": "=10+10", "A4": "=15+15", "A5": "=20+20"},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "does not carry the results those formulas produce" in message
    assert "desktop version of Excel" in message
    # The generic ratio message would send the student after the wrong thing.
    assert "did not meet the expected match ratio" not in message
    assert test_method.__score__ == 0


def test_uncached_formula_results_named_in_search_mode(fix_syspath):
    """Search mode reports the same cause when nothing can be found."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_without_cached_values(
        fix_syspath / "submission.xlsx",
        cells={"C1": "=5+5", "C2": "=10+10", "C3": "=15+15", "C4": "=20+20"},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            range_matches_reference=False,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "does not carry the results those formulas produce" in message
    assert test_method.__score__ == 0


def test_uncached_message_stands_alone(fix_syspath):
    """The assignment hint is about the values, which are not the problem."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_without_cached_values(
        fix_syspath / "submission.xlsx",
        cells={"A2": "=5+5", "A3": "=10+10", "A4": "=15+15", "A5": "=20+20"},
    )

    message = failure_message(
        series_test_method(entries=("A2", "A5"), hint="See step 4 of the task.")
    )

    assert "does not carry the results those formulas produce" in message
    assert message.endswith("upload the copy Excel saved.")
    assert "See step 4 of the task." not in message
    assert "match" not in message


def test_some_uncached_cells_are_named(fix_syspath):
    """A sheet that saved some results names the cells that lack one."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cells={"A4": "=15+15", "A5": "=20+20"},
        cached={"A2": ("=5+5", 10), "A3": ("=10+10", 20)},
    )

    message = failure_message(
        series_test_method(entries=("A2", "A5"), hint="See step 4 of the task.")
    )

    assert "2 cells whose formulas have no saved result" in message
    assert "A4, A5." in message
    assert message.endswith("upload the copy Excel saved.")
    assert "See step 4 of the task." not in message


def test_uncached_cell_does_not_hide_a_wrong_one(fix_syspath):
    """A wrong value beside an uncached formula is still reported."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cells={"A5": "=20+20"},
        cached={"A2": ("=5+5", 10), "A3": ("=10+1", 11), "A4": ("=15+15", 30)},
    )

    message = failure_message(
        series_test_method(entries=("A2", "A5"), hint="See step 4 of the task.")
    )

    assert "1 cell whose formula has no saved result" in message
    assert "A5." in message
    assert "Apart from that, 1 of 4 cells doesn't match: A3." in message
    assert "See step 4 of the task." in message


def test_saved_empty_string_is_not_called_uncached(fix_syspath):
    """A formula that works out to "" has a result, and it is the wrong one."""

    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10, "A3": 20})
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cached={"A2": ('=IF(1>2,1,"")', ""), "A3": ('=IF(1>2,1,"")', "")},
    )

    message = failure_message(
        series_test_method(entries=("A2", "A3"), hint="See step 4 of the task.")
    )

    assert "saved" not in message
    assert "2 of 2 cells don't match: A2, A3." in message
    assert "See step 4 of the task." in message
    assert not formulas_lack_cached_values("submission.xlsx", "Sheet1")


def test_uncached_array_formula_covers_every_cell_it_fills(fix_syspath):
    """Only the first cell of an array formula holds it in the file."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cells={"A2": ArrayFormula(ref="A2:A5", text="=C2:C5*10")},
        cached={"B1": ("=5+5", 10)},
    )

    message = failure_message(series_test_method(entries=("A2", "A5")))

    assert "4 cells whose formulas have no saved result" in message
    assert "A2, A3, A4, A5." in message
    assert "Apart from that" not in message


def test_wrong_values_are_not_blamed_on_caching(fix_syspath):
    """A workbook with cached results keeps the ordinary failure message."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook_with_cached_formulas(
        fix_syspath / "submission.xlsx",
        cached={
            "A2": ("=5+5", 10),
            "A3": ("=10+10", 20),
            "A4": ("=15+15", 999),
            "A5": ("=20+20", 40),
        },
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "did not meet the expected match ratio" in message
    assert "does not carry the results" not in message


def test_typed_values_are_not_blamed_on_caching(fix_syspath):
    """A workbook with no formulas at all keeps the ordinary message."""

    write_workbook(
        fix_syspath / "reference.xlsx",
        cells={"A2": 10, "A3": 20, "A4": 30, "A5": 40},
    )
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"A2": 1, "A3": 2, "A4": 3, "A5": 4},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A5"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError) as exc_info:
        test_method()

    message = " ".join(str(exc_info.value).split())
    assert "did not meet the expected match ratio" in message
    assert "does not carry the results" not in message


def test_formulas_lack_cached_values_helper(fix_syspath):
    """The detector needs a formula present and every result missing."""

    uncached = fix_syspath / "uncached.xlsx"
    write_workbook_without_cached_values(uncached, cells={"A2": "=5+5"})
    assert formulas_lack_cached_values(str(uncached), "Sheet1") is True

    cached = fix_syspath / "cached.xlsx"
    write_workbook_with_cached_formulas(cached, cached={"A2": ("=5+5", 10)})
    assert formulas_lack_cached_values(str(cached), "Sheet1") is False

    typed = fix_syspath / "typed.xlsx"
    write_workbook(typed, cells={"A2": 10})
    assert formulas_lack_cached_values(str(typed), "Sheet1") is False


# Units are prose, and students spell the same unit several ways.  These
# cover `series_canonicalize_units`, which compares string cells by their
# canonical unit instead of by exact text.  See ENGR 131 task 6.1.2, whose
# Table 2 Units column holds "%/year", "%", and "unitless".
UNIT_REFERENCE = {"F11": "%/year", "F12": "%", "F13": "unitless"}


@pytest.mark.parametrize(
    "submitted",
    [
        {"F11": "%/year", "F12": "%", "F13": "unitless"},
        {"F11": "percent per year", "F12": "percent", "F13": "unitless"},
        {"F11": "Percentage/yr", "F12": "Percentage", "F13": "Unitless"},
        {"F11": "per cent per year", "F12": "PER CENT", "F13": "unitless"},
        {"F11": "pct/year", "F12": " pct ", "F13": "unitless"},
    ],
)
def test_passing_canonicalized_units(fix_syspath, submitted):
    write_workbook(fix_syspath / "reference.xlsx", cells=UNIT_REFERENCE)
    write_workbook(fix_syspath / "submission.xlsx", cells=submitted)

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


@pytest.mark.parametrize(
    "submitted",
    [
        # A different unit, not a different spelling of the same one.
        {"F11": "%/day", "F12": "%", "F13": "unitless"},
        # The unit is missing where the reference has one.
        {"F11": "%/year", "F12": None, "F13": "unitless"},
    ],
)
def test_failing_canonicalized_units(fix_syspath, submitted):
    write_workbook(fix_syspath / "reference.xlsx", cells=UNIT_REFERENCE)
    write_workbook(fix_syspath / "submission.xlsx", cells=submitted)

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError):
        test_method()

    assert test_method.__score__ == 0


def test_canonicalized_units_is_opt_in(fix_syspath):
    """Without the flag, a spelling variant still fails."""

    write_workbook(fix_syspath / "reference.xlsx", cells=UNIT_REFERENCE)
    write_workbook(
        fix_syspath / "submission.xlsx",
        cells={"F11": "percent per year", "F12": "percent", "F13": "unitless"},
    )

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError):
        test_method()

    assert test_method.__score__ == 0


def test_canonicalized_units_leaves_numbers_alone(fix_syspath):
    """The flag must not loosen a numeric comparison."""

    write_workbook(fix_syspath / "reference.xlsx", cells={"A2": 10, "A3": 20})
    write_workbook(fix_syspath / "submission.xlsx", cells={"A2": 10, "A3": 21})

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("A2", "A3"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError):
        test_method()

    assert test_method.__score__ == 0


def test_doc_func_canonicalized_units():
    built_class = build(
        Options(
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class()

    assert built_instance.test_data_series_match_reference_0.__doc__ == (
        "Check that the data series in range F11:F13 on sheet"
        " `<first worksheet>` exactly matches the reference values,"
        " comparing units by meaning rather than spelling."
    )


@pytest.mark.parametrize(
    "submitted",
    [
        # Description wrapped around the unit, which students write when the
        # units column sits next to a named quantity.
        {"F11": "percent of households per year", "F12": "percent of households", "F13": "unitless"},
        {"F11": "% of households/year", "F12": "% of households", "F13": "N/A"},
        {"F11": "Percentage of Households per Year", "F12": "Percet of Households", "F13": "none"},
        # A blank cell is how a student writes "this quantity has no unit".
        {"F11": "%/year", "F12": "%", "F13": None},
        {"F11": "%/year", "F12": "%", "F13": "   "},
    ],
)
def test_passing_units_ignore_description_and_blank_dimensionless(fix_syspath, submitted):
    write_workbook(fix_syspath / "reference.xlsx", cells=UNIT_REFERENCE)
    write_workbook(fix_syspath / "submission.xlsx", cells=submitted)

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0
    test_method()

    assert test_method.__score__ == test_method.__weight__


@pytest.mark.parametrize(
    "submitted",
    [
        # Blank only counts where the reference names no unit.  These two
        # cells do name one.
        {"F11": None, "F12": "%", "F13": "unitless"},
        {"F11": "%/year", "F12": "", "F13": "unitless"},
        # Description alone names no unit.
        {"F11": "%/year", "F12": "of households", "F13": "unitless"},
        # A different unit still fails, description or not.
        {"F11": "% of households/day", "F12": "%", "F13": "unitless"},
        {"F11": "%/year", "F12": "kg of households", "F13": "unitless"},
    ],
)
def test_failing_units_blank_or_wrong_unit(fix_syspath, submitted):
    write_workbook(fix_syspath / "reference.xlsx", cells=UNIT_REFERENCE)
    write_workbook(fix_syspath / "submission.xlsx", cells=submitted)

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F11", "F13"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError):
        test_method()

    assert test_method.__score__ == 0


def test_blank_does_not_pass_a_graded_word(fix_syspath):
    """A blank cell must not match a Yes/No answer, only a dimensionless unit."""

    write_workbook(fix_syspath / "reference.xlsx", cells={"F17": "Yes", "F18": "No"})
    write_workbook(fix_syspath / "submission.xlsx", cells={"F17": None, "F18": "No"})

    built_class = build(
        Options(
            weight=1,
            required_files=("submission.xlsx",),
            entries=("F17", "F18"),
            series_canonicalize_units=True,
            kwargs={"reference_file": "reference.xlsx"},
        )
    )
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    test_method = built_instance.test_data_series_match_reference_0

    with pytest.raises(AssertionError):
        test_method()

    assert test_method.__score__ == 0


# ---------------------------------------------------------------------------
# Naming the cells that do not match, without giving the expected values away.
# ---------------------------------------------------------------------------


def series_test_method(**options):
    """Return the built test method for a check against reference.xlsx."""

    settings = {
        "weight": 1,
        "required_files": ("submission.xlsx",),
        "kwargs": {"reference_file": "reference.xlsx"},
    } | options
    built_class = build(Options(**settings))
    built_instance = built_class(methodName="test_data_series_match_reference_0")
    return built_instance.test_data_series_match_reference_0


def failure_message(test_method):
    """Run a check that must fail and return its message on one line."""

    with pytest.raises(AssertionError) as exc_info:
        test_method()
    assert test_method.__score__ == 0
    return " ".join(str(exc_info.value).split())


def column(letter, first_row, values):
    """Return a cell -> value mapping for a run of values down a column."""

    return {f"{letter}{first_row + i}": value for i, value in enumerate(values)}


# Values with no pattern, so none can be mistaken for its neighbor.
READINGS = (417, 938, 256, 871, 604, 129, 785, 342, 593, 160, 726)


def test_failing_cells_are_counted_and_named(fix_syspath):
    submitted = list(READINGS)
    submitted[3:6] = [1, 2, 3]
    write_workbook(fix_syspath / "reference.xlsx", cells=column("B", 11, READINGS))
    write_workbook(fix_syspath / "submission.xlsx", cells=column("B", 11, submitted))

    message = failure_message(series_test_method(entries=("B11", "B21")))

    assert "3 of 11 cells don't match: B14, B15, B16." in message
    # The expected values are the answers.
    for value in READINGS[3:6]:
        assert str(value) not in message


def test_one_failing_cell_reads_as_one(fix_syspath):
    write_workbook(fix_syspath / "reference.xlsx", cells={"B2": 5, "C2": 6})
    write_workbook(fix_syspath / "submission.xlsx", cells={"B2": 5, "C2": 7})

    message = failure_message(series_test_method(entries=("B2", "C2")))

    assert "1 of 2 cells doesn't match: C2." in message


def test_long_list_of_failing_cells_is_shortened(fix_syspath):
    write_workbook(
        fix_syspath / "reference.xlsx", cells=column("A", 1, range(100, 140))
    )
    write_workbook(fix_syspath / "submission.xlsx", cells=column("A", 1, [0] * 40))

    message = failure_message(series_test_method(entries=("A1", "A40")))

    assert "40 of 40 cells don't match: A1, A2," in message
    assert "A10, and 30 more." in message
    assert "A11" not in message


def test_failing_cells_are_named_where_the_series_moved_to(fix_syspath):
    """A moved series with one bad value names that value's own cell."""

    submitted = list(READINGS)
    submitted[4] = 1
    write_workbook(fix_syspath / "reference.xlsx", cells=column("B", 11, READINGS))
    write_workbook(fix_syspath / "submission.xlsx", cells=column("B", 13, submitted))

    message = failure_message(series_test_method(entries=("B11", "B21")))

    assert "There, 1 of 11 cells doesn't match: B17." in message


@pytest.mark.parametrize("ratio", [1.0, 0.95])
def test_failing_cells_are_named_in_search_mode(fix_syspath, ratio):
    submitted = list(READINGS)
    submitted[2] = 1
    write_workbook(fix_syspath / "reference.xlsx", cells=column("B", 11, READINGS))
    write_workbook(fix_syspath / "submission.xlsx", cells=column("D", 4, submitted))

    message = failure_message(
        series_test_method(
            entries=("B11", "B21"), range_matches_reference=False, ratio=ratio
        )
    )

    assert "1 of 11 cells doesn't match: D6." in message


# ---------------------------------------------------------------------------
# Inserted rows and columns.  One or two values are never searched for, so
# they are read at a shifted address only when the longer ranges around them
# show the shift.
# ---------------------------------------------------------------------------

SUMMARY_SHEET = {
    "A1": "Tank level log",
    "A3": "Reading",
    "B3": "Level",
    **column("A", 4, range(1, 12)),
    **column("B", 4, READINGS),
    "D3": "Summary",
    "D5": "Highest",
    "E5": 938,
    "D6": "Ends",
    "E6": 417,
    "F6": 726,
}
ONE_CELL = ("E5", "E5")
TWO_CELLS = ("E6", "F6")


def insert(cells, rows=0, columns=0, before_row=1, before_column=1):
    """Return *cells* as they sit after blank rows or columns are inserted."""

    moved = {}
    for cell, value in cells.items():
        row, col = coordinate_to_tuple(cell)
        row += rows if row >= before_row else 0
        col += columns if col >= before_column else 0
        moved[f"{get_column_letter(col)}{row}"] = value
    return moved


def summary_check(submitted, entries, **options):
    """Return a check of *entries* with *submitted* graded against the summary."""

    write_workbook("reference.xlsx", cells=SUMMARY_SHEET)
    write_workbook("submission.xlsx", cells=submitted)
    return series_test_method(entries=entries, **options)


@pytest.mark.parametrize("entries", [ONE_CELL, TWO_CELLS])
@pytest.mark.parametrize(
    "insertion",
    [
        pytest.param({"rows": 1}, id="row at the top"),
        pytest.param({"rows": 1, "before_row": 3}, id="row above the data"),
        pytest.param({"rows": 2}, id="two rows"),
        pytest.param({"columns": 1}, id="column before the data"),
    ],
)
def test_inserted_line_does_not_fail_a_short_check(fix_syspath, entries, insertion):
    test_method = summary_check(insert(SUMMARY_SHEET, **insertion), entries)
    test_method()
    assert test_method.__score__ == test_method.__weight__


def test_inserted_row_with_formulas_required(fix_syspath):
    """The shifted cell has to hold a formula, as the original one did."""

    moved = insert(SUMMARY_SHEET, rows=1)
    test_method = summary_check(moved, ONE_CELL, series_require_formulas=True)
    message = failure_message(test_method)
    assert "Cell `E6` on sheet `Sheet1` must contain a formula." in message
    assert "1 inserted row" in message

    del moved["E6"]
    write_workbook_with_cached_formulas(
        "submission.xlsx", cells=moved, cached={"E6": ("=MAX(B5:B15)", 938)}
    )
    test_method()
    assert test_method.__score__ == test_method.__weight__


@pytest.mark.parametrize(
    "insertion, cell", [({"rows": 1}, "E6"), ({"columns": 1}, "F5")]
)
def test_wrong_value_at_the_shifted_address_fails(fix_syspath, insertion, cell):
    submitted = insert(SUMMARY_SHEET, **insertion) | {cell: 1}
    message = failure_message(summary_check(submitted, ONE_CELL))
    assert f"1 of 1 cell doesn't match: {cell}." in message
    assert "1 inserted" in message
    assert "938" not in message


@pytest.mark.parametrize("insertion", [{}, {"rows": 1}, {"columns": 1}])
@pytest.mark.parametrize("offset", [(0, 1), (1, 0), (2, 0), (0, 3)])
def test_value_in_a_scratch_cell_fails(fix_syspath, insertion, offset):
    """The right number beside the answer cell earns nothing."""

    submitted = {k: v for k, v in SUMMARY_SHEET.items() if k not in ("E6", "F6")}
    del submitted["E5"]
    row, col = 5 + offset[0], 5 + offset[1]
    submitted[f"{get_column_letter(col)}{row}"] = 938
    failure_message(summary_check(insert(submitted, **insertion), ONE_CELL))


@pytest.mark.parametrize("insertion", [{}, {"rows": 1}, {"columns": 1}])
def test_swapped_answer_columns_fail(fix_syspath, insertion):
    submitted = SUMMARY_SHEET | {"E6": 726, "F6": 417}
    failure_message(summary_check(insert(submitted, **insertion), TWO_CELLS))


def test_swapped_data_columns_are_not_an_insertion(fix_syspath):
    """Two columns trading places move one of them right, as an insertion does."""

    swapped = {}
    for cell, value in SUMMARY_SHEET.items():
        letter, rest = cell[0], cell[1:]
        if int(rest) >= 3:
            letter = {"A": "B", "B": "A"}.get(letter, letter)
        swapped[letter + rest] = value
    swapped["F5"] = swapped.pop("E5")
    failure_message(summary_check(swapped, ONE_CELL))


def test_columns_that_disagree_are_not_an_insertion(fix_syspath):
    """Cells pushed down in one column leave the rest of the sheet in place."""

    submitted = {k: v for k, v in SUMMARY_SHEET.items() if k[0] != "B"}
    submitted |= insert(
        {k: v for k, v in SUMMARY_SHEET.items() if k[0] == "B"}, rows=1
    )
    submitted["E6"] = submitted.pop("E5")
    failure_message(summary_check(submitted, ONE_CELL))


@pytest.mark.parametrize("answer", [938, "Rising"])
def test_row_inserted_below_the_target_does_not_move_it(fix_syspath, answer):
    """A row inserted under the answer is no reason to look below the answer.

    The answer itself is not evidence of where the answer belongs.
    """

    reference = {"B1": answer, **column("A", 5, READINGS)}
    submitted = insert(reference, rows=1, before_row=4)
    submitted["B2"] = submitted.pop("B1")
    write_workbook("reference.xlsx", cells=reference)
    write_workbook("submission.xlsx", cells=submitted)
    failure_message(series_test_method(entries=("B1", "B1")))


def test_inserted_row_respects_disabled_relocation(fix_syspath):
    submitted = insert(SUMMARY_SHEET, rows=1)
    test_method = summary_check(submitted, ONE_CELL, series_allow_relocation=False)
    message = failure_message(test_method)
    assert "1 of 1 cell doesn't match: E5." in message
    assert "If you inserted a row or column" in message


def test_unknown_shift_suggests_checking_for_an_insertion(fix_syspath):
    """With no longer range to go by, the message says what to look for."""

    write_workbook("reference.xlsx", cells={"A2": "Highest", "B2": 938})
    write_workbook("submission.xlsx", cells={"A3": "Highest", "B3": 938})
    message = failure_message(series_test_method(entries=("B2", "B2")))
    assert "If you inserted a row or column" in message


def test_wrong_value_on_an_unmoved_sheet_does_not_mention_insertions(fix_syspath):
    message = failure_message(summary_check(SUMMARY_SHEET | {"E5": 1}, ONE_CELL))
    assert "1 of 1 cell doesn't match: E5." in message
    assert "inserted" not in message

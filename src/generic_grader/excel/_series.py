"""Shared helpers for Excel data series checks."""

from math import isclose

from openpyxl.utils.cell import get_column_letter, range_boundaries

from generic_grader.excel._units import DIMENSIONLESS, canonicalize_label, unit_tokens


def _normalize_value(value):
    if isinstance(value, str):
        return value.strip().casefold()
    return value


def _values_match(
    a,
    b,
    relative_tolerance: float,
    absolute_tolerance: float,
    canonicalize_units: bool = False,
) -> bool:
    a_value = _normalize_value(a)
    b_value = _normalize_value(b)

    if isinstance(a_value, bool) or isinstance(b_value, bool):
        return a_value == b_value

    # A units cell is prose.  Compare the units it names rather than its
    # text, so neither the spelling of a unit nor the description a student
    # wraps around it decides the grade: "%", "percent", and "percent of
    # households" all name the same unit.  A blank cell is how a student
    # writes "this quantity has no unit", so it counts against a
    # dimensionless reference and against nothing else.
    if canonicalize_units and isinstance(b_value, str):
        reference_units = unit_tokens(b_value)

        if a_value is None or (isinstance(a_value, str) and not a_value):
            return reference_units == [DIMENSIONLESS]

        if isinstance(a_value, str):
            submitted_units = unit_tokens(a_value)
            # Neither side names a unit, so there is nothing to compare by
            # meaning.  Fall back to the canonical text rather than calling
            # two unrelated descriptions equal.
            if not reference_units and not submitted_units:
                return canonicalize_label(a_value) == canonicalize_label(b_value)
            return submitted_units == reference_units

    if isinstance(a_value, (int, float)) and isinstance(b_value, (int, float)):
        return isclose(
            float(a_value),
            float(b_value),
            rel_tol=relative_tolerance,
            abs_tol=absolute_tolerance,
        )

    return a_value == b_value


def _series_ratio(
    candidate: list,
    target: list,
    relative_tolerance: float,
    absolute_tolerance: float,
    canonicalize_units: bool = False,
) -> float:
    if len(candidate) != len(target):
        return 0.0

    if not target:
        return 1.0

    n_matches = sum(
        _values_match(c, t, relative_tolerance, absolute_tolerance, canonicalize_units)
        for c, t in zip(candidate, target, strict=True)
    )
    return n_matches / len(target)


def _coord(row: int, col: int) -> str:
    return f"{get_column_letter(col)}{row}"


# A long range that is wrong from top to bottom would bury the rest of the
# message, so a list of cells stops here and counts the rest.
MAX_LISTED_CELLS = 10


def list_cells(coordinates: list) -> str:
    """Name the cells at the (row, column) *coordinates*, shortening long lists."""

    listed = ", ".join(_coord(row, col) for row, col in coordinates[:MAX_LISTED_CELLS])
    remainder = len(coordinates) - MAX_LISTED_CELLS
    return f"{listed}, and {remainder} more" if remainder > 0 else listed


def iter_series_coordinates(series: dict):
    """Yield the (row, column) of each cell in a row or column series."""

    min_col, min_row, max_col, max_row = range_boundaries(
        f"{series['start_cell']}:{series['end_cell']}"
    )
    for row in range(min_row, max_row + 1):
        for col in range(min_col, max_col + 1):
            yield row, col


def mismatched_cells(
    sheet,
    window: dict,
    target: list,
    relative_tolerance: float,
    absolute_tolerance: float,
    canonicalize_units: bool = False,
) -> list:
    """Return the (row, column) of each cell in *window* that misses *target*."""

    return [
        (row, col)
        for (row, col), wanted in zip(
            iter_series_coordinates(window), target, strict=True
        )
        if not _values_match(
            sheet.cell(row, col).value,
            wanted,
            relative_tolerance,
            absolute_tolerance,
            canonicalize_units,
        )
    ]


def describe_mismatches(coordinates: list, total: int) -> str:
    """Say how many of *total* cells are wrong, and which, but not why.

    The expected values stay out of the message: the grader would otherwise
    hand the student the answers.
    """

    noun = "cell" if total == 1 else "cells"
    verb = "doesn't" if len(coordinates) == 1 else "don't"
    return (
        f"{len(coordinates)} of {total} {noun} {verb} match:"
        f" {list_cells(coordinates)}."
    )


def normalize_search_orientation(search_orientation: str) -> tuple[str, ...]:
    orientation = search_orientation.strip().lower()
    if orientation in {"either", "both"}:
        return ("row", "column")
    if orientation in {"row", "rows", "horizontal"}:
        return ("row",)
    if orientation in {"column", "columns", "col", "vertical"}:
        return ("column",)
    raise ValueError(
        "`kwargs['search_orientation']` must be one of"
        " 'either', 'row', or 'column'."
    )


def extract_series_from_range(sheet, start_cell: str, end_cell: str) -> dict:
    """Extract a single row/column series from a sheet range."""

    min_col, min_row, max_col, max_row = range_boundaries(f"{start_cell}:{end_cell}")

    if min_row != max_row and min_col != max_col:
        raise ValueError(
            "Data series checks require a single row or single column range"
            " for `entries`, e.g. ('A2', 'A10') or ('B4', 'H4')."
        )

    if min_row == max_row:
        orientation = "row"
        values = [sheet.cell(min_row, col).value for col in range(min_col, max_col + 1)]
    else:
        orientation = "column"
        values = [sheet.cell(row, min_col).value for row in range(min_row, max_row + 1)]

    return {
        "orientation": orientation,
        "values": values,
        "start_cell": _coord(min_row, min_col),
        "end_cell": _coord(max_row, max_col),
    }


def find_best_series_window(
    sheet,
    target: list,
    search_orientation: str,
    relative_tolerance: float,
    absolute_tolerance: float,
    canonicalize_units: bool = False,
):
    """Return the best matching row/column window for target values."""

    if not target:
        return None

    max_row = sheet.max_row
    max_col = sheet.max_column
    if max_row == 0 or max_col == 0:
        return None

    length = len(target)
    orientations = normalize_search_orientation(search_orientation)

    best_match = None
    best_ratio = -1.0

    if "row" in orientations and length <= max_col:
        for row in range(1, max_row + 1):
            for col in range(1, max_col - length + 2):
                candidate = [sheet.cell(row, col + i).value for i in range(length)]
                ratio = _series_ratio(
                    candidate,
                    target,
                    relative_tolerance,
                    absolute_tolerance,
                    canonicalize_units,
                )
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_match = {
                        "orientation": "row",
                        "start_cell": _coord(row, col),
                        "end_cell": _coord(row, col + length - 1),
                        "ratio": ratio,
                    }

    if "column" in orientations and length <= max_row:
        for col in range(1, max_col + 1):
            for row in range(1, max_row - length + 2):
                candidate = [sheet.cell(row + i, col).value for i in range(length)]
                ratio = _series_ratio(
                    candidate,
                    target,
                    relative_tolerance,
                    absolute_tolerance,
                    canonicalize_units,
                )
                if ratio > best_ratio:
                    best_ratio = ratio
                    best_match = {
                        "orientation": "column",
                        "start_cell": _coord(row, col),
                        "end_cell": _coord(row + length - 1, col),
                        "ratio": ratio,
                    }

    return best_match


def find_series_windows(
    sheet,
    target: list,
    search_orientation: str,
    relative_tolerance: float,
    absolute_tolerance: float,
    min_ratio: float,
    canonicalize_units: bool = False,
):
    """Return every row/column window whose match ratio is at least min_ratio.

    Windows are sorted by ratio (descending); ties keep scan order (rows
    before columns, top-left first), so callers get a deterministic
    preference order.
    """

    if not target:
        return []

    max_row = sheet.max_row
    max_col = sheet.max_column
    if max_row == 0 or max_col == 0:
        return []

    length = len(target)
    orientations = normalize_search_orientation(search_orientation)
    windows = []

    if "row" in orientations and length <= max_col:
        for row in range(1, max_row + 1):
            for col in range(1, max_col - length + 2):
                candidate = [sheet.cell(row, col + i).value for i in range(length)]
                ratio = _series_ratio(
                    candidate,
                    target,
                    relative_tolerance,
                    absolute_tolerance,
                    canonicalize_units,
                )
                if ratio >= min_ratio:
                    windows.append(
                        {
                            "orientation": "row",
                            "start_cell": _coord(row, col),
                            "end_cell": _coord(row, col + length - 1),
                            "ratio": ratio,
                        }
                    )

    if "column" in orientations and length <= max_row:
        for col in range(1, max_col + 1):
            for row in range(1, max_row - length + 2):
                candidate = [sheet.cell(row + i, col).value for i in range(length)]
                ratio = _series_ratio(
                    candidate,
                    target,
                    relative_tolerance,
                    absolute_tolerance,
                    canonicalize_units,
                )
                if ratio >= min_ratio:
                    windows.append(
                        {
                            "orientation": "column",
                            "start_cell": _coord(row, col),
                            "end_cell": _coord(row + length - 1, col),
                            "ratio": ratio,
                        }
                    )

    windows.sort(key=lambda window: -window["ratio"])
    return windows


def find_exact_series_window(
    sheet,
    target: list,
    search_orientation: str,
    relative_tolerance: float,
    absolute_tolerance: float,
    canonicalize_units: bool = False,
):
    """Return a matching row/column window only when all values match."""

    best = find_best_series_window(
        sheet,
        target,
        search_orientation,
        relative_tolerance,
        absolute_tolerance,
        canonicalize_units,
    )
    if best is None:
        return None
    if best["ratio"] >= 1.0:
        return best
    return None

"""Work out whether a student inserted rows or columns into a sheet.

One row inserted at the top of a correct workbook moves every answer off
the cell a check reads.  A range of three or more values can be found
again by its own contents.  One or two values cannot: they turn up by
coincidence, and a correct number in a scratch column is not an answer in
the right place.

So a short range is never searched for.  The reference workbook's longer
ranges are, and where they sit in the submission says how far the sheet
moved.  The short range is then read at that one address and nowhere else.
"""

from openpyxl.utils.cell import coordinate_to_tuple, get_column_letter

from generic_grader.excel._series import _values_match

# A range is evidence of where a sheet sits only when it is long enough,
# and varied enough, not to turn up somewhere by coincidence.
MIN_ANCHOR_LENGTH = 3

ROWS, COLUMNS = 0, 1


def _filled_cells(sheet) -> dict:
    """Map (row, column) to value for every cell that is not blank.

    Formatting a whole column makes a sheet a million rows tall, and
    ``iter_rows`` would create every one of those cells.  ``_cells`` holds
    only the cells the file contains.
    """

    return {
        coordinate: cell.value
        for coordinate, cell in sheet._cells.items()
        if cell.value is not None and str(cell.value).strip() != ""
    }


def _runs(cells: dict) -> list:
    """Return the unbroken vertical and horizontal runs long enough to use."""

    runs = []
    for step_row, step_col in ((1, 0), (0, 1)):
        for row, col in cells:
            if (row - step_row, col - step_col) in cells:
                continue  # Not the first cell of its run.
            run = []
            while (row, col) in cells:
                run.append((row, col))
                row, col = row + step_row, col + step_col
            values = {str(cells[cell]).strip().casefold() for cell in run}
            if len(values) >= MIN_ANCHOR_LENGTH:
                runs.append(run)
    return runs


def _labels(cells: dict) -> list:
    """Return the text cells whose wording appears once, as runs of one."""

    seen = {}
    for cell, value in cells.items():
        if isinstance(value, str):
            seen.setdefault(value.strip().casefold(), []).append(cell)
    return [found for found in seen.values() if len(found) == 1]


def _find(anchor: list, ref_cells: dict, sub_cells: dict) -> list:
    """Return every (rows, columns) offset at which *anchor* is intact."""

    def matches(cell, row, col):
        return (row, col) in sub_cells and _values_match(
            sub_cells[row, col], ref_cells[cell], 1e-7, 0.0
        )

    first_row, first_col = anchor[0]
    return [
        (row - first_row, col - first_col)
        for row, col in sub_cells
        if all(
            matches(cell, cell[0] + row - first_row, cell[1] + col - first_col)
            for cell in anchor
        )
    ]


def find_insertion(ref_sheet, sub_sheet, target: list) -> tuple[int, int] | None:
    """Return how far inserted rows or columns moved the *target* cells.

    *target* lists the (row, column) cells a check reads.  The result is an
    offset in (rows, columns): ``(0, 0)`` when the target has not moved,
    and None when it is not certain, which includes every case where two
    parts of the sheet disagree.

    Inserting rows moves everything from some row down by the same amount
    and leaves everything above it in place.  An offset is reported only if
    the whole sheet fits that picture:

    * at least one long range moved, and everything that moved, moved by
      the same number of rows or the same number of columns;
    * nothing below something that moved is still in its old place;
    * something that moved starts no lower than the target, so the target
      is known to be below the insertion too.

    The target's own cells are never used as evidence.  Columns work the
    same way, reading "right of" for "below".
    """

    ref_cells = _filled_cells(ref_sheet)
    for cell in target:
        ref_cells.pop(cell, None)
    sub_cells = _filled_cells(sub_sheet)

    moved, in_place, long_range_moved = [], [], False
    for anchors, is_long in ((_runs(ref_cells), True), (_labels(ref_cells), False)):
        for anchor in anchors:
            offsets = _find(anchor, ref_cells, sub_cells)
            if not offsets or len(_find(anchor, ref_cells, ref_cells)) > 1:
                continue  # Not there, or repeated and so no guide to position.
            if (0, 0) in offsets:
                in_place.append(anchor)
            elif len(offsets) == 1:
                moved.append((offsets[0], anchor))
                long_range_moved = long_range_moved or is_long

    def last_in_place(axis):
        return max((anchor[-1][axis] for anchor in in_place), default=0)

    def first_target(axis):
        return min(cell[axis] for cell in target)

    # An insertion that moved the target also moved everything past it.
    if all(last_in_place(axis) >= first_target(axis) for axis in (ROWS, COLUMNS)):
        return (0, 0)

    # Nothing moved.  A blank target could still be the gap an insertion
    # left just ahead of it, with nothing beyond it to show for the move.
    if in_place and not moved and any(cell in sub_cells for cell in target):
        return (0, 0)

    offsets = {offset for offset, _ in moved}
    if not long_range_moved or len(offsets) > 1:
        return None

    [offset] = offsets
    if offset[ROWS] > 0 and offset[COLUMNS] == 0:
        axis = ROWS
    elif offset[COLUMNS] > 0 and offset[ROWS] == 0:
        axis = COLUMNS
    else:
        return None

    # The insertion is at or before the first line that moved, and after
    # the last line still in place.
    first_moved = min(anchor[0][axis] for _, anchor in moved)
    if last_in_place(axis) >= first_moved or first_target(axis) < first_moved:
        return None
    return offset


def describe_insertion(offset: tuple[int, int]) -> str:
    """Name an offset the way a student would, such as "1 inserted row"."""

    count = max(offset)
    noun = "row" if offset[ROWS] else "column"
    return f"{count} inserted {noun}{'s' if count > 1 else ''}"


def shift_series(series: dict, offset: tuple[int, int]) -> dict:
    """Return *series* with its start and end cells moved by *offset*."""

    def shift(cell):
        row, col = coordinate_to_tuple(cell)
        return f"{get_column_letter(col + offset[COLUMNS])}{row + offset[ROWS]}"

    return series | {
        "start_cell": shift(series["start_cell"]),
        "end_cell": shift(series["end_cell"]),
    }

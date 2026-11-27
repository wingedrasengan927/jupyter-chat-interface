from typing import Any


def parse_active_cell(nb_content: dict[str, Any], cell_id: str | None) -> tuple[int, dict[str, Any]]:
    """Return (index, metadata) for the cell matching `cell_id` from `nb read --json` output."""
    if cell_id is None:
        raise LookupError("Active cell id is None.")

    for cell in nb_content.get("cells", []):
        if cell.get("id") == cell_id:
            return cell["index"], cell.get("metadata") or {}

    raise LookupError(f"Cell with id {cell_id!r} not found in notebook content.")


def remove_unwanted_cells(
    nb_content: dict[str, Any], active_cell_index: int
) -> list[dict[str, Any]]:
    """Return non-hidden cells before `active_cell_index`."""
    filtered_cells: list[dict[str, Any]] = []
    for cell in nb_content.get("cells", []):
        metadata = cell.get("metadata") or {}
        if cell["index"] < active_cell_index and metadata.get("hidden") is not True:
            filtered_cells.append(cell)
    return filtered_cells


def remove_empty_cells(cells: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return cells whose `source` is not empty."""
    filtered_cells: list[dict[str, Any]] = []
    for cell in cells:
        source = "".join(cell.get("source", []))
        if source.strip():
            filtered_cells.append(cell)
    return filtered_cells

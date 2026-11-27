from typing import Any


def parse_active_cell(nb_content: dict[str, Any], cell_id: str | None) -> tuple[int, dict[str, Any]]:
    """Return (index, metadata) for the cell matching `cell_id` from `nb read --json` output."""
    if cell_id is None:
        raise LookupError("Active cell id is None.")

    for idx, cell in enumerate(nb_content.get("cells", [])):
        if cell.get("id") == cell_id:
            return cell.get("index", idx), cell.get("metadata") or {}

    raise LookupError(f"Cell with id {cell_id!r} not found in notebook content.")

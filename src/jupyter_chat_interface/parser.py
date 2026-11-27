import json
from typing import Any

CELL_HEADER_PREFIX = "@@cell "


def parse_active_cell(nb_output: str, cell_id: str) -> tuple[int, dict[str, Any]]:
    """Parse `nb read` output and return (index, metadata) for the cell matching `cell_id`."""
    for line in nb_output.splitlines():
        if not line.startswith(CELL_HEADER_PREFIX):
            continue
        try:
            header = json.loads(line[len(CELL_HEADER_PREFIX):])
        except json.JSONDecodeError:
            continue
        if header.get("id") == cell_id:
            return header["index"], header.get("metadata", {})

    raise LookupError(f"Cell with id {cell_id!r} not found in nb read output.")

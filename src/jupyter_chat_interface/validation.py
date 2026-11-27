from typing import Any


class CellValidationError(ValueError):
    """Raised when the active cell is not eligible to run the magic command."""


def validate_active_cell(cell_metadata: dict[str, Any]) -> None:
    """Validate that the active cell is neither hidden nor an agent output cell."""
    if cell_metadata.get("hidden") is True:
        raise CellValidationError("The command cannot be run in a hidden cell.")
    if cell_metadata.get("agent_out") is True:
        raise CellValidationError("The command cannot be run in an agent output cell.")

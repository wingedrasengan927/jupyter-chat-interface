from pathlib import Path
import re
from typing import Any

from .helpers import prepare_image_dir, resolve_markdown_attachments, save_output_images

ANSI_ESCAPE_RE = re.compile(r"\x1b\[[0-9;]*m")


def parse_active_cell(nb_content: dict[str, Any], cell_id: str | None) -> tuple[int, dict[str, Any]]:
    """Return (index, metadata) for the cell matching `cell_id` from `nb read --json` output."""
    if cell_id is None:
        raise LookupError("Active cell id is None.")

    for cell in nb_content.get("cells", []):
        if cell.get("id") == cell_id:
            return cell["index"], cell.get("metadata") or {}

    raise LookupError(f"Cell with id {cell_id!r} not found in notebook content.")


def get_next_agent_out_cell_id(
    nb_content: dict[str, Any], active_cell_index: int
) -> str | None:
    """Return the cell ID directly below `active_cell_index` if it is an `agent_out` cell."""
    for cell in nb_content.get("cells", []):
        if cell.get("index") == active_cell_index + 1:
            metadata = cell.get("metadata") or {}
            if metadata.get("agent_out") is True:
                return cell.get("id")
            return None
    return None


def is_prompt_cell(cell: dict[str, Any]) -> bool:
    """Return True if the cell is a code cell invoking the `%%agy` magic."""
    if cell.get("cell_type") != "code":
        return False
    source = "".join(cell.get("source", [])).strip()
    if not source:
        return False
    return source.splitlines()[0].strip().startswith("%%agy")


def remove_unwanted_cells(
    nb_content: dict[str, Any], active_cell_index: int
) -> list[dict[str, Any]]:
    """Return non-hidden cells up to and including `active_cell_index`.

    If a hidden cell is a `%%agy` prompt cell, an `agent_out` cell directly
    below it is also excluded.
    """
    filtered_cells: list[dict[str, Any]] = []
    skip_next_agent_out = False

    for cell in nb_content.get("cells", []):
        if cell["index"] > active_cell_index:
            break

        metadata = cell.get("metadata") or {}
        if skip_next_agent_out:
            skip_next_agent_out = False
            if metadata.get("agent_out") is True:
                continue

        if metadata.get("hidden") is True:
            if is_prompt_cell(cell):
                skip_next_agent_out = True
            continue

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


def format_cells(cells: list[dict[str, Any]], image_dir: Path | None = None) -> str:
    """Format filtered cells into a single prompt string."""
    if image_dir is not None:
        prepare_image_dir(image_dir)

    sections: list[str] = []
    for cell in cells:
        source = "".join(cell.get("source", []))
        metadata = cell.get("metadata") or {}
        cell_type = cell.get("cell_type")

        attachments = cell.get("attachments")
        if attachments and image_dir is not None:
            source = resolve_markdown_attachments(source, attachments, image_dir)

        if metadata.get("agent_out") is True:
            sections.append(f"agent_output:\n{source}")
        elif cell_type == "markdown":
            sections.append(f"user_input:\n{source}")
        elif cell_type == "code":
            cleaned_lines: list[str] = []
            for line in source.splitlines():
                # remove line that loads the plugin
                if line.strip() == "%load_ext jupyter_chat_interface":
                    continue
                cleaned_lines.append(line)

            cleaned_source = "\n".join(cleaned_lines).strip()
            if not cleaned_source:
                continue

            code_lines = cleaned_source.splitlines()
            if code_lines[0].strip().startswith("%%agy"):
                prompt = "\n".join(code_lines[1:]).strip()
                if prompt:
                    sections.append(f"user_prompt:\n{prompt}")
                continue

            sections.append(f"user_input_code:\n{cleaned_source}")

            output_parts: list[str] = []
            img_paths: list[str] = []
            for output in cell.get("outputs", []):
                output_type = output.get("output_type")

                if output_type == "stream":
                    text = "".join(output.get("text", [])).rstrip("\n")
                    if text:
                        output_parts.append(text)
                elif output_type == "execute_result":
                    text_plain = output.get("data", {}).get("text/plain")
                    if text_plain:
                        output_parts.append("".join(text_plain).rstrip("\n"))
                    if image_dir is not None:
                        for path in save_output_images(output, image_dir):
                            img_paths.append(str(path))
                elif output_type == "display_data":
                    if image_dir is not None:
                        for path in save_output_images(output, image_dir):
                            img_paths.append(str(path))
                elif output_type == "error":
                    traceback = output.get("traceback", [])
                    if traceback:
                        clean_tb = ANSI_ESCAPE_RE.sub("", "\n".join(traceback))
                        output_parts.append(clean_tb)
                    else:
                        ename = output.get("ename", "")
                        evalue = output.get("evalue", "")
                        output_parts.append(f"{ename}: {evalue}".strip(": "))

            if output_parts:
                output_text = "\n".join(output_parts)
                sections.append(f"code_output:\n{output_text}")

            if img_paths:
                img_text = "\n".join(img_paths)
                sections.append(f"img_output_path:\n{img_text}")

    return "\n\n".join(sections)

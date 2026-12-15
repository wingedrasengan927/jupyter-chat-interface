import base64
from pathlib import Path
import re
import uuid
import shutil

SUPPORTED_MIME_TYPES = {"image/png", "image/jpeg"}
IMG_DIR_NAME = ".jp_chat_media"
PROMPT_MAGICS = ("%%agy", "%%codex")

def parse_nb_content_json(content_json, active_cell_id, include_traceback=False):
    img_dir = Path(IMG_DIR_NAME)

    # clear previous media
    if img_dir.is_dir():
        shutil.rmtree(img_dir)

    img_dir.mkdir(parents=True)

    content = []
    skip_next_agent_out = False
    reached_active_cell = False
    for cell in content_json["cells"]:
        # only run until and including the active cell
        if reached_active_cell: break

        # every cell is guaranteed to have a cell type and a cell id
        cell_type = cell["cell_type"]
        cell_id = cell["id"]

        if cell_id == active_cell_id: reached_active_cell = True

        # check if hidden
        metadata = cell.get("metadata", {})
        hidden = metadata.get("hidden", False)

        # throw error if active cell is hidden
        if hidden and reached_active_cell:
            raise ValueError("Active cell cannot be hidden")

        # if a prompt cell is hidden, exclude the corresponding output as well
        is_prompt = cell_type == "code" and is_prompt_cell(cell)
        if is_prompt: skip_next_agent_out = bool(hidden)

        # exclude hidden cells
        if hidden: continue

        if cell_type == "markdown":
            is_agent_out = metadata.get("agent_out", False)
            if is_agent_out and skip_next_agent_out: continue

            cell_content = parse_markdown_cell(cell, img_dir)
        elif cell_type == "code":
            cell_content = parse_prompt_cell(cell) if is_prompt else parse_code_cell(cell, img_dir, include_traceback)
        else:
            continue

        if cell_content: content.append(cell_content)

    return "\n\n".join(content)

def parse_markdown_cell(cell, img_dir):
    metadata = cell.get("metadata", {})

    # get md cell type
    md_cell_type = "user_input"
    if metadata.get("agent_out", False):
        md_cell_type = "agent_out"

    # parse text
    md_content = "".join(cell["source"])

    # parse images
    for attach_name, attach_content in cell.get("attachments", {}).items():
        # attach_content is a dict with a single key-value pair
        # it has the following format: {mime_type: raw_data}
        mime_type, raw_data = next(iter(attach_content.items()))
        if mime_type not in SUPPORTED_MIME_TYPES:
            continue

        # write image to img_dir
        file_path = img_dir / attach_name
        file_path_resolved = save_image(raw_data, file_path)

        md_content = md_content.replace(f"attachment:{attach_name}", str(file_path_resolved))

    return f"{md_cell_type}:\n{md_content}" if len(md_content.strip()) > 0 else ""

def parse_code_cell(cell, img_dir, include_traceback = False):
    user_code_input = "".join(cell["source"])
    if len(user_code_input.strip()) == 0:
        return ""

    code_output = []
    for out in cell.get("outputs", []):
        output_type = out.get("output_type")
        if output_type == "stream":
            result = parse_out_type_stream(out)
        elif output_type == "error":
            result = parse_out_type_error(out, include_traceback)
        elif output_type in ("execute_result", "display_data"):
            result = parse_out_type_data(out, img_dir)
        else:
            continue
        if result: code_output.append(result)

    code_output_text = "\n".join(code_output)
    if len(code_output_text) == 0:
        return f"user_code_input:\n{user_code_input}"

    return f"user_code_input:\n{user_code_input}\n\ncode_output:\n{code_output_text}"

def parse_out_type_stream(out):
    return "".join(out["text"])

def parse_out_type_error(out, include_traceback=False):
    if not include_traceback:
        return f"{out['ename']}: {out['evalue']}"

    traceback_text = "\n".join(out["traceback"])

    # strip ANSI color codes
    traceback_text_parsed = re.sub(r'\x1b\[[0-9;]+m', '', traceback_text)

    return traceback_text_parsed

def parse_out_type_data(out, img_dir):
    if "image/jpeg" in out["data"] or "image/png" in out["data"]:
        mime_type = "image/png" if "image/png" in out["data"] else "image/jpeg"
        extension = mime_type.split("/")[-1]

        img_bytes = out["data"][mime_type]
        file_path = img_dir / f"{uuid.uuid4().hex}.{extension}"

        file_path_resolved = save_image(img_bytes, file_path)
        return str(file_path_resolved)
    elif "text/plain" in out["data"]:
        return "".join(out["data"]["text/plain"])
    elif "text/html" in out["data"]:
        return "".join(out["data"]["text/html"])

    return ""

# helper function to save an image
def save_image(img_bytes, file_path):
    img_bytes_decoded = base64.b64decode(img_bytes)
    file_path.write_bytes(img_bytes_decoded)
    return file_path.resolve()

def is_prompt_cell(cell):
    cell_content = "".join(cell["source"])
    return cell_content.startswith(PROMPT_MAGICS)

def parse_prompt_cell(cell):
    cell_content = "".join(cell["source"])
    user_prompt = "".join(cell_content.splitlines(keepends=True)[1:])
    return f"user_prompt:\n{user_prompt}"

def is_next_cell_agent_out(content_json, active_cell_id):
    "check if the cell immediately after the active cell is of type agent_out"

    cells = content_json["cells"]
    active_cell = next(cell for cell in cells if cell["id"] == active_cell_id)
    active_cell_idx = active_cell["index"]
    next_cell_idx = active_cell_idx + 1

    if next_cell_idx >= len(cells): return (False, None)

    # extract next cell details
    next_cell = cells[next_cell_idx]
    next_cell_id = next_cell["id"]
    next_cell_metadata = next_cell.get("metadata", {})
    is_agent_out = next_cell_metadata.get("agent_out", False)

    return (is_agent_out, next_cell_id)

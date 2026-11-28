import base64
import hashlib
from pathlib import Path
import shutil
from typing import Any

IMAGE_MIME_EXTENSIONS = {
    "image/png": "png",
    "image/jpeg": "jpeg",
}


def prepare_image_dir(image_dir: Path) -> Path:
    """Clear and recreate the temporary directory used for extracted notebook images."""
    if image_dir.exists():
        shutil.rmtree(image_dir)
    image_dir.mkdir(parents=True, exist_ok=True)
    return image_dir


def save_output_images(output: dict[str, Any], image_dir: Path) -> list[Path]:
    """Decode base64 PNG/JPEG images from a cell output and save them to `image_dir`."""
    data = output.get("data") or {}
    saved_paths: list[Path] = []

    for mime, ext in IMAGE_MIME_EXTENSIONS.items():
        encoded = data.get(mime)
        if not encoded:
            continue

        if isinstance(encoded, list):
            encoded = "".join(encoded)

        image_bytes = base64.b64decode(encoded)
        digest = hashlib.sha256(image_bytes).hexdigest()[:16]
        image_path = image_dir / f"{digest}.{ext}"
        image_path.write_bytes(image_bytes)
        saved_paths.append(image_path)

    return saved_paths


def resolve_markdown_attachments(
    source: str, attachments: dict[str, Any], image_dir: Path
) -> str:
    """Save PNG/JPEG markdown attachments to `image_dir` and replace `attachment:<name>` refs with file paths."""
    updated_source = source
    for attachment_name, mime_bundle in attachments.items():
        ref = f"attachment:{attachment_name}"
        if ref not in updated_source:
            continue

        for mime, ext in IMAGE_MIME_EXTENSIONS.items():
            encoded = mime_bundle.get(mime)
            if not encoded:
                continue

            if isinstance(encoded, list):
                encoded = "".join(encoded)

            image_bytes = base64.b64decode(encoded)
            safe_name = Path(attachment_name).name
            if not Path(safe_name).suffix:
                safe_name = f"{safe_name}.{ext}"

            image_path = image_dir / safe_name
            image_path.write_bytes(image_bytes)
            updated_source = updated_source.replace(ref, str(image_path))
            break

    return updated_source

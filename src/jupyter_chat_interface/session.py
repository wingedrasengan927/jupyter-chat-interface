from dataclasses import dataclass
import json
import os
from pathlib import Path
import urllib.request

import ipykernel
from jupyter_server.serverapp import list_running_servers


@dataclass(frozen=True)
class NotebookSession:
    notebook_name: str
    notebook_path: Path
    server_url: str
    token: str


def get_current_session() -> NotebookSession:
    """Return the current notebook's name, path, Jupyter server URL, and token."""
    try:
        connection_file = Path(ipykernel.get_connection_file()).stem
        kernel_id = connection_file.split("-", 1)[1]
    except Exception as exc:
        raise FileNotFoundError("Not running inside an active ipykernel.") from exc

    for srv in list_running_servers():
        token = srv.get("token") or os.environ.get("JUPYTERHUB_API_TOKEN", "")
        query = f"?token={token}" if token else ""
        sessions_url = f"{srv['url']}api/sessions{query}"

        try:
            with urllib.request.urlopen(sessions_url, timeout=0.5) as resp:
                sessions = json.load(resp)
        except Exception:
            continue

        for sess in sessions:
            if sess.get("kernel", {}).get("id") == kernel_id:
                rel_path = Path(sess["path"])
                root_dir = Path(srv.get("root_dir") or srv.get("notebook_dir", ""))
                return NotebookSession(
                    notebook_name=rel_path.stem,
                    notebook_path=root_dir / rel_path,
                    server_url=srv["url"],
                    token=token,
                )

    raise FileNotFoundError("Could not find an active Jupyter session for this kernel.")


def get_active_cell_id(shell) -> str | None:
    """Return the active JupyterLab cellId from the current execute_request, if available."""
    get_parent = getattr(shell, "get_parent", None)
    if get_parent is None:
        return None
    parent = get_parent()
    if not isinstance(parent, dict):
        return None
    return parent.get("metadata", {}).get("cellId")

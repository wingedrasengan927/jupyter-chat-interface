import json
import subprocess
from typing import Any


def run_command(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a CLI command and return its completed process result."""
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


def nb_status(*, validate: bool = False, as_json: bool = False) -> subprocess.CompletedProcess[str]:
    """Run `nb status` to inspect the current Jupyter server connection."""
    cmd = ["nb", "status"]
    if validate:
        cmd.append("--validate")
    if as_json:
        cmd.append("--json")
    return run_command(cmd, check=False)


def is_connected(server_url: str | None = None) -> bool:
    """Return True if `nb` has a valid connection (optionally matching `server_url`)."""
    status = nb_status(as_json=True)
    if status.returncode != 0:
        return False

    try:
        data = json.loads(status.stdout)
    except json.JSONDecodeError:
        return False

    if not isinstance(data, dict):
        return False

    if server_url is not None:
        if (data.get("server_url") or "").rstrip("/") != server_url.rstrip("/"):
            return False

    return nb_status(validate=True).returncode == 0


def nb_connect(server_url: str, token: str) -> subprocess.CompletedProcess[str]:
    """Connect the `nb` CLI to the given Jupyter server."""
    return run_command([
        "nb",
        "connect",
        "--server",
        server_url.rstrip("/"),
        "--token",
        token,
    ])


def ensure_connected(
    server_url: str,
    token: str,
) -> subprocess.CompletedProcess[str] | None:
    """Connect only if no valid connection exists for `server_url`."""
    if not is_connected(server_url):
        return nb_connect(server_url, token)
    return None


def nb_read_json(notebook_name: str) -> dict[str, Any]:
    """Read notebook content as parsed JSON using `nb read --json`."""
    result = run_command(["nb", "read", "--json", notebook_name])
    return json.loads(result.stdout)

import json
import subprocess
from typing import Any


def run_command(cmd: list[str], *, check: bool = True) -> subprocess.CompletedProcess[str]:
    """Run a CLI command and return its completed process result."""
    return subprocess.run(cmd, capture_output=True, text=True, check=check)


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


def nb_read_json(notebook_name: str) -> dict[str, Any]:
    """Read notebook content as parsed JSON using `nb read --json`."""
    result = run_command(["nb", "read", "--json", notebook_name])
    return json.loads(result.stdout)

import errno
import json
from pathlib import Path
import subprocess
from typing import Any


class AgentExecutionError(RuntimeError):
    """Raised when running the `agy` CLI fails."""


def run_command(
    cmd: list[str], *, check: bool = True, input: str | None = None
) -> subprocess.CompletedProcess[str]:
    """Run a CLI command and return its completed process result."""
    return subprocess.run(cmd, input=input, capture_output=True, text=True, check=check)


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


def nb_add_agent_out_cell(
    notebook_name: str,
    content: str,
    *,
    after: str | None = None,
) -> subprocess.CompletedProcess[str]:
    """Add a markdown cell with `agent_out` metadata using `nb cell add`."""
    cmd = [
        "nb",
        "cell",
        "add",
        notebook_name,
        "-t",
        "markdown",
        "-s",
        "-",
        "--metadata",
        json.dumps({"agent_out": True}),
    ]
    if after is not None:
        cmd.extend(["--after", after])
    return run_command(cmd, input=content)


def nb_update_cell(
    notebook_name: str,
    cell_id: str,
    content: str,
) -> subprocess.CompletedProcess[str]:
    """Update an existing cell's source content using `nb cell update`."""
    return run_command(
        [
            "nb",
            "cell",
            "update",
            notebook_name,
            "--cell",
            cell_id,
            "-s",
            "-",
        ],
        input=content,
    )


def run_agy(prompt: str, cwd: Path) -> str:
    """Run `agy -p=<prompt>` in a subprocess and return its stdout."""
    cmd = ["agy", f"-p={prompt}"]
    try:
        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=cwd,
        )
    except FileNotFoundError as exc:
        raise AgentExecutionError(
            "`agy` CLI not found. Ensure `agy` is installed and available in PATH."
        ) from exc
    except OSError as exc:
        if exc.errno == errno.E2BIG:
            raise AgentExecutionError(
                "Formatted prompt exceeds the OS command-line argument length limit."
            ) from exc
        raise AgentExecutionError(f"Failed to launch `agy`: {exc}") from exc

    with proc:
        try:
            stdout, stderr = proc.communicate()
        except KeyboardInterrupt:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
            raise

    if proc.returncode != 0:
        details = stderr.strip() or stdout.strip() or "No error output."
        raise AgentExecutionError(f"`agy` exited with code {proc.returncode}: {details}")

    return stdout

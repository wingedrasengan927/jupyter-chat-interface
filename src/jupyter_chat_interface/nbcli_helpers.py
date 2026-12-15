import subprocess
import json

def run_command(
    cmd: list[str], input: str | None = None
):
    return subprocess.run(cmd, input=input, capture_output=True, text=True)


def nb_connect(server_url: str, token: str):
    return run_command([
        "nb",
        "connect",
        "--server",
        server_url.rstrip("/"),
        "--token",
        token,
    ])

def nb_read_json(notebook_path: str):
    result = run_command(["nb", "read", "--json", notebook_path])
    return json.loads(result.stdout)

def nb_agent_out_insert_after(
        notebook_path: str, 
        content: str, 
        active_cell_id: str
    ):
    "insert agent_out cell after the active cell"
    cmd = [
        "nb",
        "cell",
        "add",
        notebook_path,
        "-t",
        "markdown",
        "-s",
        "-",
        "--metadata",
        json.dumps({"agent_out": True}),
        "--after",
        active_cell_id
    ]
    return run_command(cmd, input=content)

def nb_agent_out_update(
    notebook_path: str,
    cell_id: str,
    content: str,
):
    "update existing agent_out cell"
    return run_command(
        [
            "nb",
            "cell",
            "update",
            notebook_path,
            "--cell",
            cell_id,
            "-s",
            "-",
        ],
        input=content,
    )
from IPython.core.magic import (Magics, magics_class,
                                cell_magic)
from IPython.core.magic_arguments import argument, magic_arguments, parse_argstring
from ipylab import JupyterFrontEnd
from .jupyter_helpers import *
from .nbcli_helpers import *
from .parser import parse_nb_content_json, is_next_cell_agent_out


@magics_class
class ChatMagics(Magics):
    def __init__(self, shell):
        super(ChatMagics, self).__init__(shell)
        self.active_cell_id = None

    @cell_magic
    @magic_arguments()
    @argument("-m", "--model", default=None, help="An optional argument to select the model")
    def agy(self, line, cell):
        "run antigravity in headless mode with parsed content as input"
        args = parse_argstring(self.agy, line)
        model = args.model

        nb_path, nb_json_raw, nb_content_parsed = self.connect_and_parse()

        cmd = ["agy", "-p"]
        if model:
            cmd.extend(["--model", model])

        result = run_command(cmd, input=nb_content_parsed)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or f"agy exited with code {result.returncode}")

        self.insert_model_response(result.stdout, nb_json_raw, nb_path)

    @cell_magic
    @magic_arguments()
    @argument("-m", "--model", default=None, help="An optional argument to select the model")
    def codex(self, line, cell):
        "run codex cli in headless mode (using exec) with parsed content as input"
        args = parse_argstring(self.codex, line)
        model = args.model

        nb_path, nb_json_raw, nb_content_parsed = self.connect_and_parse()

        cmd = ["codex", "exec", "--ephemeral"]
        if model:
            cmd.extend(["--model", model])

        result = run_command(cmd, input=nb_content_parsed)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or f"codex exited with code {result.returncode}")

        self.insert_model_response(result.stdout, nb_json_raw, nb_path)

    def pre_run_cell(self, info):
        self.active_cell_id = info.cell_id

    def connect_and_parse(self):
        app = JupyterFrontEnd()
        session = app.sessions.current_session

        server_details = find_jupyter_server(session)
        if server_details is None:
            raise ValueError("Jupyter Server not found")

        url, token = server_details
        nb_connect(url, token)

        nb_path = get_full_nb_path(session)
        nb_json_raw = nb_read_json(nb_path)

        nb_content_parsed = parse_nb_content_json(nb_json_raw, self.active_cell_id)

        return nb_path, nb_json_raw, nb_content_parsed

    def insert_model_response(self, res, content_json, nb_path):
        is_agent_out, next_cell_id = is_next_cell_agent_out(content_json, self.active_cell_id)
        if is_agent_out:
            nb_agent_out_update(nb_path, next_cell_id, res)
        else:
            nb_agent_out_insert_after(nb_path, res, self.active_cell_id)

def load_ipython_extension(ipython):
    magics = ChatMagics(ipython)
    ipython.events.register('pre_run_cell', magics.pre_run_cell)
    ipython.register_magics(magics)

def unload_ipython_extension(ipython):
    # unregister the callback function
    magics = ipython.magics_manager.registry.get('ChatMagics')
    if magics: ipython.events.unregister('pre_run_cell', magics.pre_run_cell)
from IPython.core.magic import (Magics, magics_class,
                                cell_magic)
from IPython.core.magic_arguments import argument, magic_arguments, parse_argstring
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

        cmd = ["agy", "-p"]
        if model:
            cmd.extend(["--model", model])

        self.run_core_logic(cmd)

    @cell_magic
    @magic_arguments()
    @argument("-m", "--model", default=None, help="An optional argument to select the model")
    def codex(self, line, cell):
        "run codex cli in headless mode (using exec) with parsed content as input"
        args = parse_argstring(self.codex, line)
        model = args.model

        cmd = ["codex", "exec", "--ephemeral"]
        if model:
            cmd.extend(["--model", model])

        self.run_core_logic(cmd)

    def pre_run_cell(self, info):
        self.active_cell_id = info.cell_id

    def run_core_logic(self, cli_cmd):
        # establish connection and fetch notebook name
        nb_path = connect_and_find_notebook_path(self.active_cell_id)

        # read and parse notebook content
        nb_json_raw = nb_read_json(nb_path)
        nb_content_parsed = parse_nb_content_json(nb_json_raw, self.active_cell_id)

        # run the content through the model
        result = run_command(cli_cmd, input=nb_content_parsed)
        if result.returncode != 0:
            raise RuntimeError(result.stderr or f"cli exited with code {result.returncode}")

        # insert or update agent_out_cell
        is_agent_out, next_cell_id = is_next_cell_agent_out(nb_json_raw, self.active_cell_id)

        if is_agent_out:
            nb_agent_out_update(nb_path, next_cell_id, result.stdout)
        else:
            nb_agent_out_insert_after(nb_path, result.stdout, self.active_cell_id)


def load_ipython_extension(ipython):
    magics = ChatMagics(ipython)
    ipython.events.register('pre_run_cell', magics.pre_run_cell)
    ipython.register_magics(magics)

def unload_ipython_extension(ipython):
    # unregister the callback function
    magics = ipython.magics_manager.registry.get('ChatMagics')
    if magics: ipython.events.unregister('pre_run_cell', magics.pre_run_cell)
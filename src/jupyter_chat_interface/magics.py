from IPython.core.magic import Magics, cell_magic, magics_class

from .parser import (
    format_cells,
    get_next_agent_out_cell_id,
    parse_active_cell,
    remove_empty_cells,
    remove_unwanted_cells,
)
from .runner import (
    nb_add_agent_out_cell,
    nb_connect,
    nb_read_json,
    nb_update_cell,
    run_agy,
)
from .session import get_active_cell_id, get_current_session
from .validation import validate_active_cell


@magics_class
class ChatMagics(Magics):
    @cell_magic
    def agy(self, line: str, cell: str):
        cell_id = get_active_cell_id(self.shell)
        session = get_current_session()

        nb_connect(session.server_url, session.token)
        nb_content = nb_read_json(session.notebook_name)

        cell_index, cell_metadata = parse_active_cell(nb_content, cell_id)
        validate_active_cell(cell_metadata)

        cells = remove_unwanted_cells(nb_content, cell_index)
        cells = remove_empty_cells(cells)
        cwd = session.notebook_path.parent
        image_dir = cwd / ".jupyter_chat_interface_temp"
        formatted = format_cells(cells, image_dir=image_dir)
        response = run_agy(formatted, cwd=cwd)
        output = response.rstrip("\n")
        next_agent_out_id = get_next_agent_out_cell_id(nb_content, cell_index)
        if next_agent_out_id is not None:
            nb_update_cell(session.notebook_name, next_agent_out_id, output)
        else:
            nb_add_agent_out_cell(
                session.notebook_name,
                output,
                after=cell_id,
            )


def load_ipython_extension(ipython):
    ipython.register_magics(ChatMagics)

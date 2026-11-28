from IPython.core.magic import Magics, cell_magic, magics_class

from .parser import (
    format_cells,
    parse_active_cell,
    remove_empty_cells,
    remove_unwanted_cells,
)
from .runner import nb_connect, nb_read_json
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
        image_dir = session.notebook_path.parent / ".jupyter_chat_interface_temp"
        formatted = format_cells(cells, image_dir=image_dir)
        print(formatted)


def load_ipython_extension(ipython):
    ipython.register_magics(ChatMagics)

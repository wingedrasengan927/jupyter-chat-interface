from IPython.core.magic import Magics, cell_magic, magics_class

from .parser import parse_active_cell
from .runner import ensure_connected, nb_read_json
from .session import get_active_cell_id, get_current_session
from .validation import validate_active_cell


@magics_class
class ChatMagics(Magics):
    @cell_magic
    def agy(self, line: str, cell: str):
        cell_id = get_active_cell_id(self.shell)
        session = get_current_session()

        ensure_connected(session.server_url, session.token)
        nb_content = nb_read_json(session.notebook_name)

        cell_index, cell_metadata = parse_active_cell(nb_content, cell_id)
        validate_active_cell(cell_metadata)
        print(f"Cell Index: {cell_index}")
        print(f"Cell Metadata: {cell_metadata}")


def load_ipython_extension(ipython):
    ipython.register_magics(ChatMagics)

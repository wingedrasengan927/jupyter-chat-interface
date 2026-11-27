from .magics import ChatMagics, load_ipython_extension

__all__ = ["ChatMagics", "load_ipython_extension", "main"]


def main() -> None:
    print("Hello from jupyter-chat-interface!")

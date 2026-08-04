from util import get_uv_binary
from config import DATA_DIR, MANAGED_BINARY

if __name__ == "__main__":
    try:
        binary = str(get_uv_binary())
    except Exception as e:
        binary = str(e)

    print("Installation dir:", DATA_DIR)
    print("uv binary for installation and running of LSP server:", binary)
    print("LSP server launcher:", MANAGED_BINARY)

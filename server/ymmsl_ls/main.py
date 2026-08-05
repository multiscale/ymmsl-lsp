import sys
from .language_server import server


def main() -> None:
    server.start_io()


if __name__ == "__main__":
    main()

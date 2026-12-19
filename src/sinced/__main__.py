import sys

from sinced.commands import CommandHandler
from sinced.database import get_db_handler


def main() -> None:
    params = sys.argv[1:]
    db_handler = get_db_handler()

    with CommandHandler(db_handler, out_stream=sys.stdout.write) as cmd_handler:
        cmd_handler.run(*params)


if __name__ == "__main__":
    main()

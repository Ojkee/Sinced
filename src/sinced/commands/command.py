from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import Any

from sinced.database import DatabaseHandler


class CommandPattern(ABC):
    def __init__(
        self,
        db_handler: DatabaseHandler,
        out_stream: Callable[[str], int | Any],
        *params: str,
    ) -> None:
        self.undoable = True
        self._out_stream = out_stream
        self._db_handler = db_handler
        self._params = list(params)

    @abstractmethod
    def execute(self) -> None: ...

    @abstractmethod
    def undo(self) -> None: ...

    @property
    @abstractmethod
    def help(self) -> str: ...

    @property
    def db_handler(self) -> DatabaseHandler:
        if self._db_handler is None:
            raise ValueError(f"Need to set database handler for {type(self).__name__}")
        return self._db_handler

    @property
    def out_stream(self) -> Callable[[str], int | Any]:
        return self._out_stream

    @db_handler.setter
    def db_handler(self, value: DatabaseHandler) -> None:
        self._db_handler = value

    def __getstate__(self) -> object:
        state = self.__dict__.copy()
        state["_db_handler"] = None
        return state

    def __setstate__(self, state) -> None:
        self.__dict__.update(state)  # type: ignore

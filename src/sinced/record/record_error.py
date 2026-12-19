class ParsingFlagError(Exception):
    def __init__(self, flag: str, *args: object) -> None:
        super().__init__(*args)
        self.flag = flag

    def __str__(self) -> str:
        return f"Value after {self.flag} needs to be a posivive number"


class RecordSyntaxError(Exception):
    def __init__(self, *args: object) -> None:
        super().__init__(*args)

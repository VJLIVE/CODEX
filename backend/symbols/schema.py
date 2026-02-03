from typing import TypedDict


class Symbol(TypedDict):
    symbol: str
    type: str
    file: str
    exported: bool
    line_start: int
    line_end: int

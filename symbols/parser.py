from tree_sitter import Language, Parser
import os

BASE_DIR = os.path.dirname(os.path.dirname(__file__))
LIB_PATH = os.path.join(BASE_DIR, "symbols", "build", "languages.so")

TS_LANGUAGE = Language(LIB_PATH, "typescript")
TSX_LANGUAGE = Language(LIB_PATH, "tsx")


def get_parser(is_tsx: bool = False) -> Parser:
    parser = Parser()
    parser.set_language(TSX_LANGUAGE if is_tsx else TS_LANGUAGE)
    return parser

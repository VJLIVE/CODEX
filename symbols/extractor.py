from symbols.parser import get_parser
from symbols.schema import Symbol


def extract_symbols(code: str, file_path: str) -> list[Symbol]:
    is_tsx = file_path.endswith(".tsx")
    parser = get_parser(is_tsx)

    tree = parser.parse(code.encode("utf-8"))
    root = tree.root_node

    symbols: list[Symbol] = []

    def walk(node):
        # Function declarations
        if node.type == "function_declaration":
            name = node.child_by_field_name("name")
            if name:
                symbols.append({
                    "symbol": code[name.start_byte:name.end_byte],
                    "type": "function",
                    "file": file_path,
                    "exported": False,
                    "line_start": node.start_point[0] + 1,
                    "line_end": node.end_point[0] + 1,
                })

        # Exported functions / variables
        if node.type == "export_statement":
            for child in node.children:
                if child.type in ("function_declaration", "lexical_declaration"):
                    name = child.child_by_field_name("name")
                    if name:
                        symbols.append({
                            "symbol": code[name.start_byte:name.end_byte],
                            "type": "export",
                            "file": file_path,
                            "exported": True,
                            "line_start": child.start_point[0] + 1,
                            "line_end": child.end_point[0] + 1,
                        })

        for c in node.children:
            walk(c)

    walk(root)
    return symbols

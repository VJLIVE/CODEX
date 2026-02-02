def load_code_snippet(file_path: str, start_line: int, end_line: int) -> str:
    try:
        with open(file_path, "r", encoding="utf-8", errors="ignore") as f:
            lines = f.readlines()

        if start_line <= 0 or end_line > len(lines):
            return ""

        return "".join(lines[start_line - 1:end_line]).strip()
    except Exception:
        return ""

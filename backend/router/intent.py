def detect_intent(question: str) -> str:
    q = question.lower()

    structural = [
        "where is", "defined", "file", "location", "exported",
        "exists", "symbol", "function", "class"
    ]

    behavioral = [
        "how does", "how is", "why", "explain", "logic",
        "flow", "internally", "work"
    ]

    overview = [
        "what is this project", "project about", "overview",
        "purpose", "goal"
    ]

    if any(p in q for p in overview):
        return "overview"

    if any(p in q for p in structural):
        return "structural"

    if any(p in q for p in behavioral):
        return "behavioral"

    return "mixed"

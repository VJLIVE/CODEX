def is_infra_question(question: str) -> bool:
    q = question.lower()
    return any(k in q for k in [
        "database",
        "db",
        "backend",
        "server",
        "api",
        "framework"
    ])

def answer_infra(repo_profile: dict, question: str) -> str:
    q = question.lower()

    # DATABASE
    if "database" in q or "db" in q:
        pkg = repo_profile.get("package_json", {})

        # Look for explicit DB dependencies
        deps = {}
        if isinstance(pkg, dict):
            deps = {
                **pkg.get("dependencies", {}),
                **pkg.get("devDependencies", {})
            }

        for db in ["mongoose", "prisma", "sequelize", "typeorm", "pg", "mysql", "sqlite"]:
            if db in deps:
                return f"The project uses {db} as its database layer."

        return "No database usage is explicitly detected in the indexed source."

    # BACKEND
    if "backend" in q or "server" in q:
        if repo_profile.get("has_api"):
            return "The project exposes a backend API."
        if repo_profile.get("framework") == "nextjs":
            return "The project uses Next.js. No standalone backend is detected."
        return "No backend framework is explicitly detected in the indexed source."

    return "I don't know."

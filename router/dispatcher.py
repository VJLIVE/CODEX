from router.intent import detect_intent
from router.context_builder import build_context
from llm.client import ask_llm


SYSTEM_PROMPT = """
You are a senior software engineer.
Answer ONLY using the provided context.
If the answer is not present, say "I don't know."
Be precise. No hallucination.
"""


def answer_question(repo_id: str, question: str) -> str:
    intent = detect_intent(question)
    context = build_context(repo_id, intent, question)

    prompt = f"""
CONTEXT:
{context}

QUESTION:
{question}

ANSWER:
""".strip()

    return ask_llm(prompt)

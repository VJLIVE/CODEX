import requests
import json

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder"

OLLAMA_OPTIONS = {
    "temperature": 0.1,
    "top_p": 0.9,
    "top_k": 40,
    "repeat_penalty": 1.1,
    "num_predict": 512,   # Was 2048 — shorter answers are faster
    "num_ctx": 8192,      # Was 16384 — halved context window
}

SYSTEM_PROMPT = (
    "You are a senior software engineer. "
    "When given source code files and a question, you analyze the code carefully and give a clear, accurate answer. "
    "You only use the provided files as evidence. You never make up information not present in the code."
)


def ask_ollama(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": prompt,
        "stream": False,
        "options": OLLAMA_OPTIONS,
    })
    return response.json()["response"]


def ask_ollama_stream(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "system": SYSTEM_PROMPT,
        "prompt": prompt,
        "stream": True,
        "options": OLLAMA_OPTIONS,
    }, stream=True)

    for line in response.iter_lines(decode_unicode=True):
        if line:
            try:
                data = json.loads(line)
                if 'response' in data:
                    yield data['response']
                if data.get('done', False):
                    break
            except:
                pass
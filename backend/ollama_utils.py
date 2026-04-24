import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder"


OLLAMA_OPTIONS = {
    "temperature": 0.1,
    "top_p": 0.9,
    "top_k": 40,
    "repeat_penalty": 1.1,
    "num_predict": 2048,
    "num_ctx": 16384,
}


def ask_ollama(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": OLLAMA_OPTIONS,
    })

    return response.json()["response"]


def ask_ollama_stream(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": True,
        "options": OLLAMA_OPTIONS,
    }, stream=True)

    for line in response.iter_lines(decode_unicode=True):
        if line:
            try:
                import json
                data = json.loads(line)
                if 'response' in data:
                    yield data['response']
                if data.get('done', False):
                    break
            except:
                pass
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "qwen2.5-coder"


def ask_ollama(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": False,
        "options": {
            "temperature": 0.2,  # Slightly increased for more natural, descriptive responses
            "top_p": 0.9,
            "top_k": 40,
            "repeat_penalty": 1.3,
            "num_predict": 1000,
            "num_ctx": 16384
        }
    })

    return response.json()["response"]


def ask_ollama_stream(prompt):
    response = requests.post(OLLAMA_URL, json={
        "model": MODEL,
        "prompt": prompt,
        "stream": True,
        "options": {
            "temperature": 0.2,  # Slightly increased for more natural, descriptive responses
            "top_p": 0.9,
            "top_k": 40,
            "repeat_penalty": 1.3,
            "num_predict": 1000,
            "num_ctx": 16384
        }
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
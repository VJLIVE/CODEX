# CodeX AI

A local AI-powered chat interface for exploring and understanding GitHub repositories. Clone any public repo, then ask questions about the codebase in plain English — CodeX reads the relevant source files and answers using a locally-running LLM via [Ollama](https://ollama.com).

![CodeX AI Screenshot](frontend/public/Screenshot%202026-04-08%20141730.png)

---

## Features

- **Clone & analyze** — paste a GitHub URL to clone a repo directly from the UI
- **Smart file selection** — automatically scores and selects the most relevant files based on your question (no need to point it at specific files)
- **Streaming responses** — answers stream token-by-token with real-time status updates showing which files are being read
- **Markdown rendering** — responses render with full markdown support including syntax-highlighted code blocks
- **Fully local** — no data leaves your machine; everything runs through Ollama

---

## Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, React 19, TypeScript, Tailwind CSS |
| Backend | FastAPI, Python |
| LLM | Ollama (`qwen2.5-coder` by default) |
| Markdown | `react-markdown`, `rehype-highlight`, `remark-gfm` |

---

## Prerequisites

- [Node.js](https://nodejs.org/) (v18+)
- [Python](https://www.python.org/) (3.10+)
- [Ollama](https://ollama.com) installed and running
- [Git](https://git-scm.com/) available on your PATH

Pull the default model:

```bash
ollama pull qwen2.5-coder
```

---

## Getting Started

### 1. Clone this repository

```bash
git clone https://github.com/your-username/codex.git
cd codex
```

### 2. Start the backend

```bash
cd backend
pip install fastapi uvicorn requests
uvicorn main:app --reload --port 8000
```

### 3. Start the frontend

```bash
cd frontend
npm install
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) in your browser.

---

## Usage

1. Paste a GitHub repository URL into the **Clone Repository** field and click **Clone Repository** (or press Enter).
2. Once cloned, select the repo from the **Active Repository** dropdown.
3. Type a question in the chat input and press **Send** (or Enter).
4. CodeX will find relevant files, read them, and stream back an answer grounded in the actual source code.

Example questions:
- *"What does this project do?"*
- *"How does authentication work?"*
- *"What database is being used and how is it connected?"*
- *"Walk me through the payment flow"*

---

## Project Structure

```
codex/
├── backend/
│   ├── main.py           # FastAPI app — /clone, /repos, /chat endpoints
│   ├── ollama_utils.py   # Ollama API integration (streaming + non-streaming)
│   └── repo_utils.py     # Git clone, directory tree generation, file reading
└── frontend/
    ├── app/
    │   ├── page.tsx      # Main chat UI
    │   └── layout.tsx    # Root layout
    └── public/           # Static assets
```

---

## Configuration

### Changing the model

Edit `backend/ollama_utils.py`:

```python
MODEL = "qwen2.5-coder"  # Replace with any Ollama model name
```

Any model available via `ollama list` can be used here.

### Adjusting inference parameters

Also in `ollama_utils.py`, the `OLLAMA_OPTIONS` dict controls temperature, context window size, token limits, and more:

```python
OLLAMA_OPTIONS = {
    "temperature": 0.1,
    "num_ctx": 16384,
    "num_predict": 2048,
    ...
}
```

### CORS

The backend allows requests from `http://localhost:3000` by default. If you run the frontend on a different port, update `allow_origins` in `backend/main.py`.

---

## How It Works

1. **File scoring** — when you ask a question, the backend walks the cloned repo and scores every file based on keyword overlap, file type, and question intent (overview, flow, config, database, etc.). Test files, `node_modules`, `.next`, and other build artifacts are excluded.
2. **Context building** — the top-scoring files (up to 15) are read and concatenated into a prompt, with smaller files prioritized to maximize coverage within the context window.
3. **LLM call** — the prompt is sent to Ollama with a system prompt that instructs the model to answer only from the provided source code.
4. **Streaming** — the response streams back through a FastAPI `StreamingResponse` (SSE) and is rendered live in the UI.

---

## License

MIT

# 🎄 Holly: a local holiday helper agent.

Holly is a small AI agent that runs **entirely on your own computer**. It uses a small language model through [Ollama](https://ollama.com) to manage your gift list, keep an eye on your holiday budget, count down to big dates, and search your notes.

No API keys. No cloud. No monthly bill. Once the model is downloaded, it works offline.

> Built as part of the tutorial **[Build a Local AI Agent Over the Holidays: A Weekend Project with Small Language Models](#)**.

---

## ✨ Features

| Feature | What you can ask |
| --- | --- |
| 🎁 Gift list | "Add a wool scarf for Mum, it's $25" · "Mark Dad's book as bought" · "Remove Sam's socks" |
| 💰 Budget tracking | "Set my budget to $400" · "How much do I have left?" |
| 📅 Countdowns | "How many days until Christmas?" · "How long until New Year's?" |
| 📝 Your notes | "What do I need for the gingerbread cookies?" · "What's on my to-do list?" |
| 💾 Memory | Your gift list and budget are saved to `data/gifts.json` between sessions |

Under the hood, Holly is a few hundred lines of plain Python with no agent framework, just the [Ollama Python library](https://github.com/ollama/ollama-python) and a simple agent loop.

## 💬 What it looks like

```
Holly is ready (model: qwen3:4b). Type /help for ideas, /quit to leave.

You: Add a wool scarf for Mum, it's $25
  [tool] add_gift(recipient='Mum', gift='wool scarf', price=25) -> Added wool scarf for Mum ($25.00).
Holly: Done! I've added a wool scarf for Mum at $25.

You: How many days until Christmas?
  [tool] days_until(month=12, day=25) -> 24 days until 2026-12-25.
Holly: Just 24 days to go until Christmas!
```

The `[tool]` lines show you exactly which tool Holly picked and what it returned. Holly's own wording will vary from run to run.

---

## 📋 Requirements

- **Python 3.10 or newer** ([download](https://www.python.org/downloads/))
- **Ollama** ([download](https://ollama.com/download)) for macOS, Windows or Linux
- **About 4 GB of free disk space** and **8 GB of RAM** or more. A GPU helps but isn't required.

## 🚀 Quick start

### 1. Install Ollama and download a model

Install Ollama from [ollama.com/download](https://ollama.com/download) and make sure it's running. Then pull the default model:

```bash
ollama pull qwen3:4b
```

On a lower-end machine, use the smaller `llama3.2:3b` instead (see Configuration below).

### 2. Get the code

```bash
git clone https://github.com/YOUR-USERNAME/holiday-helper.git
cd holiday-helper
```

### 3. Create a virtual environment and install dependencies

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell)**

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

> If PowerShell blocks the activate script, run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, then try again.

### 4. Check your setup

```bash
python check_setup.py
```

You should see a short hello from the model. If you do, everything is connected.

### 5. Chat with Holly

```bash
python main.py
```

Type `/help` for example questions, `/reset` to start a new conversation (your gift list is kept), and `/quit` to leave.

---

## ⚙️ Configuration

Everything has a sensible default, and you can change any setting with an environment variable.

| Variable | Default | What it does |
| --- | --- | --- |
| `HOLLY_MODEL` | `qwen3:4b` | The Ollama model to use. It must support tool calling. |
| `OLLAMA_HOST` | `http://localhost:11434` | Where Ollama is running |
| `HOLLY_DATA_DIR` | `./data` | Where your gift list and notes live |
| `HOLLY_BUDGET` | `500` | Starting budget, used until you set your own |
| `HOLLY_MAX_STEPS` | `6` | Most model calls allowed for one message |
| `HOLLY_MAX_HISTORY` | `30` | Most messages kept in the conversation |
| `HOLLY_TEMPERATURE` | `0.2` | Lower means more predictable tool use |
| `HOLLY_NUM_CTX` | `8192` | The model's context window size |
| `HOLLY_THINK` | `false` | Let thinking models (like Qwen3) reason first. Slower but sometimes smarter. |
| `HOLLY_SHOW_TOOLS` | `true` | Print each tool call in the terminal |

**Example:** use a smaller model.

```bash
# macOS / Linux
ollama pull llama3.2:3b
HOLLY_MODEL=llama3.2:3b python main.py
```

```powershell
# Windows (PowerShell)
ollama pull llama3.2:3b
$env:HOLLY_MODEL="llama3.2:3b"; python main.py
```

## 📝 Adding your own notes

Drop any `.md` or `.txt` file into `data/notes/` and Holly can read and search it right away. Two sample notes are included: `recipes.md` and `todo.md`.

---

## 🧪 Running the tests

The tests use a fake model, so they run in under a second and don't need Ollama.

```bash
pip install -r requirements-dev.txt
pytest
```

## 📁 Project structure

```
holiday-helper/
├── main.py              # Terminal chat: python main.py
├── check_setup.py       # Checks Ollama and your model are working
├── agent/
│   ├── config.py        # Settings and environment variables
│   ├── storage.py       # Saves the gift list and budget to JSON
│   ├── tools.py         # The functions Holly can call
│   └── agent.py         # The system prompt and the agent loop
├── data/
│   └── notes/           # Your notes (sample recipes and to-do list)
└── tests/
    ├── test_tools.py    # Tests for every tool
    └── test_agent.py    # Tests for the agent loop, with a fake model
```

## 🛠️ Troubleshooting

| Problem | Fix |
| --- | --- |
| `Can't reach Ollama` | Open the Ollama app, or run `ollama serve` in another terminal. |
| `The model ... isn't downloaded yet` | Run `ollama pull qwen3:4b` (or the model you set). |
| `... doesn't support tool calling` | Pick a model with tool support, like `qwen3:4b` or `llama3.2:3b`. |
| Holly picks the wrong tool, or none | Rephrase more directly, try `HOLLY_THINK=true`, or use a bigger model like `qwen3:8b`. |
| Replies are slow | Use `llama3.2:3b`, close other heavy apps, or lower `HOLLY_NUM_CTX` to `4096`. |

## 🌱 Ideas for extending Holly

- **Search notes by meaning** with local embeddings (`ollama pull nomic-embed-text`)
- **Add a web interface** with [Gradio](https://www.gradio.app)
- **Add new tools**: write a function with type hints and a docstring, then add it to the list in `build_tools()`
- **Compare models**: run the same questions through different models and see which picks tools best

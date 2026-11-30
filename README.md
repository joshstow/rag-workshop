# Chat With Your Lecture Notes: a RAG workshop

A 90-minute, hands-on workshop for university students. The slides explain how **retrieval-augmented generation (RAG)** works (tokens, embeddings, cosine similarity, vector search and grounded generation); in the notebook you build it yourself, one pipeline stage at a time, into a **study assistant over your own module notes** that answers questions, quizzes you and cites the page each answer came from.

No coding experience needed: every build step is a fill-in-the-blanks cell with a word bank, a ✅ check and a solution, and optional 🔵 challenges are there for people who can already code.

Everything runs on free tools: no credit card, no paid API.

[![Open In Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/joshstow/rag-workshop/blob/main/workshop.ipynb)

## What's in the notebook

| Section | What you do |
|---|---|
| Run this first | Save a copy, learn the markers, install the libraries |
| 1. Why RAG? | Why not just upload your notes to a chatbot? Chatbot vs upload-everything vs RAG, and the two phases you'll build |
| 2. Notebook and Python: the basics | Cells, comments, variables, functions and errors; write `MY_QUESTION`, your question for the workshop |
| 3. Setup | Choose a provider (Gemini or Groq), get and load your API key, then ask the LLM about your notes *without* RAG and watch it guess |
| 4. Embed | Turn text into vectors; fill in `similarity()` (cosine similarity as a dot product) |
| 5. Load | Read PDFs (page by page), text, Markdown and Notion exports, or upload your own notes; count the records |
| 6. Chunk | Fill in the step in `chunk_text()` and see the overlap on a toy sentence |
| 7. Store | Embed every chunk into the index, `chunk_vecs` |
| 8. Retrieve | Fill in `search()`; see the scores when your notes don't cover a question |
| 9. Augment | Write the LLM's rules in plain English, fill in `build_prompt()` and see exactly what the LLM sees |
| 10. Generate | Assemble `ask()` from `search`, `build_prompt` and `generate`, then ask your question, with `[file, p.N]` citations; ⭐ count how much smaller the RAG prompt is than pasting everything |
| 11. Revise with it | `explain()`, `quiz_me()` and `summarise()` on your own topics |
| ⭐ 12. Explore | Extras by stage: tokens, vectors as arrows, guess the score, a map of your notes, chunk sizes, hit rate, ChromaDB and more |
| 13. Wrap-up | What you built, limits, ideas for extensions, glossary |

Follow the **🚀** cells first: they're the path to a working `ask()` over your notes. In **🟢** build cells you replace each `___` with one word from the word bank; the **✅** check under it tells you if it works and, if not, loads a working version so you can carry on. **🔵** challenges (write the same function from scratch) and **⭐** extras are for fast finishers or for later.

## Quick start on Google Colab (recommended)

1. Get a free Gemini API key (see [Getting API keys](#getting-api-keys)).
2. Click the **Open in Colab** badge above, then **File → Save a copy in Drive** (otherwise your changes aren't kept).
3. In Colab, click the **key icon** (Secrets) in the left sidebar, add a secret named exactly **`GEMINI_API_KEY`** with your key as the value, and switch on **Notebook access**.
4. Run the first two code cells straight away (they install the libraries and load the workshop helpers while the presenter talks), then work through the notebook from the top.

The free CPU runtime is enough; you don't need a GPU.

## Running locally

You'll need Python 3.13 (the version Colab uses; it's what the notebook is tested on). Either route works.

### With pip

```bash
git clone https://github.com/joshstow/rag-workshop.git
cd rag-workshop
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
jupyter notebook workshop.ipynb
```

### With uv (faster)

If you have [uv](https://docs.astral.sh/uv/), it can also download the right Python version for you:

```bash
git clone https://github.com/joshstow/rag-workshop.git
cd rag-workshop
uv venv --python 3.13
source .venv/bin/activate          # Windows: .venv\Scripts\activate
uv pip install -r requirements.txt
jupyter notebook workshop.ipynb
```

### Your API key when running locally

Either set an environment variable **before** starting Jupyter:

```bash
export GEMINI_API_KEY="your-key"           # macOS / Linux
$env:GEMINI_API_KEY = "your-key"           # Windows PowerShell
```

or just run the key cell and paste your key when asked (the input is hidden). The notebook never prints your key. Don't paste it into a code cell, and never commit it: `.env` files are already in `.gitignore`.

The first run downloads the embedding model (`all-MiniLM-L6-v2`, about 90 MB). After that it works offline, apart from the LLM calls.

## Getting API keys

You only need **one** provider. Gemini is the default; Groq is a backup for when Gemini is busy or you hit its rate limit.

### Gemini (Google AI Studio)

1. Go to <https://aistudio.google.com/apikey> and sign in with a Google account. A **personal** account is safest: some university Google accounts have AI Studio switched off.
2. Accept the terms, then click **Create API key** (let it create a project if asked).
3. Copy the key and store it as `GEMINI_API_KEY`.

### Groq

1. Go to <https://console.groq.com/keys> and sign up (Google or GitHub login works).
2. Click **Create API Key**, give it a name, and copy it straight away (you may not be able to view it again).
3. Store it as `GROQ_API_KEY`, then in the notebook's settings cell set `PROVIDER = "groq"` and re-run the setup cells.

### Model names

The settings cell names the models: `GEMINI_MODEL = "gemini-3.5-flash-lite"` and `GROQ_MODEL = "openai/gpt-oss-120b"` (both free-tier models as of November 2026). Providers retire models regularly. If you get a "model not found" error, check the current lists at [Gemini models](https://ai.google.dev/gemini-api/docs/models) or [Groq models](https://console.groq.com/docs/models) and update the setting.

Free tiers have rate limits. If you see a "rate limit (429)" message, wait a minute or switch `PROVIDER`.

## Using your own notes

Supported formats: **PDF** (keeps page numbers), **`.txt`**, **`.md`** and **Notion exports** (a `.zip`, or an unzipped folder of `.md` files).

- **On Colab:** in section 5a, tick the **UPLOAD** box in the "Load your own notes" cell, run it and pick your files.
- **Locally:** put your files in a folder called `my_notes/` next to the notebook (it's in `.gitignore`, so your notes won't be committed).

### Exporting from Notion

1. Open the page you want (or the parent page of your module).
2. Click the **•••** menu (top right), then **Export**.
3. Choose **Markdown & CSV** and switch on **Include subpages**.
4. Click **Export** and upload the downloaded `.zip` as it is; there's no need to unzip it.

Notion adds long IDs to file names (`Lecture 3 1a2b….md`); the notebook strips them so citations stay readable.

### Scanned PDFs

If a PDF is a scan (pictures of pages), there's no text to read and the notebook will warn you. Run it through OCR (optical character recognition) first, for example by opening it with Google Docs from Google Drive, or with a tool such as [`ocrmypdf`](https://ocrmypdf.readthedocs.io/).

No notes with you? The **sample notes folder** (`sample_notes/`) has three short, original intro machine learning notes (overfitting, the bias–variance trade-off, gradient descent) to use instead.

## Privacy

- Loading, chunking, embedding and search all happen **on your own machine** (or your Colab session).
- To answer a question, the **top few chunks of your notes and your question are sent to the LLM provider**.
- On the **free Gemini tier, Google may use what you send to improve its products** (see the [Gemini API terms](https://ai.google.dev/gemini-api/terms)). **Don't upload personal, confidential or sensitive material**, and check your university's rules before uploading course materials or using AI for assessed work.

## Repository layout

```
workshop.ipynb            the workshop notebook
requirements.txt          libraries for running locally
requirements-dev.txt      extra tools for maintainers
sample_notes/             the sample notes folder (Markdown, text and a 4-page PDF)
scripts/
  make_sample_pdf.py      regenerates sample_notes/week4_bias_variance.pdf
  check_notebook.py       runs the whole notebook to check nothing is broken
```

## For maintainers

```bash
pip install -r requirements-dev.txt        # or: uv pip install -r requirements-dev.txt
python scripts/make_sample_pdf.py          # rebuild the sample PDF (output is byte-identical)
python scripts/check_notebook.py                   # every exercise filled with its solution; all ✅ checks must pass
python scripts/check_notebook.py --mode untouched  # every exercise left blank; must still run and ask() must work
python scripts/check_notebook.py --mode rocket     # only the 🚀 path, then check ask() answers with citations
python scripts/check_notebook.py --all             # all three modes (run this before a session or a commit)
python scripts/check_notebook.py --live            # real API calls (needs a key; uses free quota)
```

The LLM is mocked unless you pass `--live`. `check_notebook.py` runs in a temporary folder, so it never leaves files in the repo. It exits with an error and names the failing cell if anything breaks.

Before each session: open the notebook from the badge on Colab and run it top to bottom with a real key.

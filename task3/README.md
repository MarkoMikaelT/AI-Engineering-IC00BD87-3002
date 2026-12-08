# Painter and Critic

Two Google ADK agents draw and refine a 200×200 PNG.

## Run

Use Python 3.11 or newer. From the project root, run:

```bash
python3 -m venv .venv 
#windows: python -m venv .venv
source .venv/bin/activate
#windows: source .venv/scripts/activate 
python -m pip install -r requirements.txt
```

Set these values in the repository root `.env` (`../.env` from `task3`). Choose a LiteLLM model that accepts image input and supports tool calling and structured output. For example:

```dotenv
OPENAI_BASE_URL=<URL>
DRAWING_MODEL=<MODEL NAME>
OPENAI_API_KEY=<API_KEY>
```

For a custom endpoint, set `DRAWING_API_BASE` and `DRAWING_API_KEY` as needed by your LiteLLM provider.

```bash
python main.py --subject "Midnight sunrise with stars in the sky"
```

Omit `--subject` to use the default prompt, `Draw a cat.`

The console shows when the Painter starts drawing or refining and when the Critic starts reviewing. Each run saves its round PNGs and a `conversation.jsonl` transcript in a fresh directory under `output/`. The transcript includes Painter and Critic messages, tool calls and results, and references to the PNGs reviewed by the Critic. Use `--output-dir` to choose another parent folder.

## Design

The Painter edits a shared Pillow canvas with line, filled ellipse, and filled polygon tools. Both agents receive the current PNG through LiteLLM. The Critic reviews the image against the subject and returns strengths, issues, and specific edits. The next Painter turn receives that review alongside the current canvas.

The Painter gets a fresh PNG after each batch of drawing commands. If the canvas repeats a state from the current turn, or the Painter uses 20 model requests, the Critic reviews the latest canvas.

ADK’s `LoopAgent` runs the Painter and then the Critic in each round. The Critic can end the loop by approving the drawing. The loop ends after 30 rounds at most.

# Painter and Critic

Two Google ADK agents draw and refine a 200×200 PNG.

## Run

Use Python 3.11 or newer. From the task3 directory, run:

```bash
python3 -m venv .venv 
#windows: python -m venv .venv
source .venv/bin/activate
#windows: source .venv/scripts/activate 
python -m pip install -r requirements.txt
```

Set these values in the repository root `.env` (`../.env` from `task3`). Choose a LiteLLM model that accepts image input and supports tool calling and structured output. 

For example:

```dotenv
OPENAI_BASE_URL=<URL>
DRAWING_MODEL=<MODEL NAME>
OPENAI_API_KEY=<API_KEY>
```

Example run:

```bash
python main.py --subject "Midnight sunrise with stars in the sky"
```

Omit `--subject` to use the default prompt, `Draw a cat.`

The console shows when the Painter starts drawing or refining and when the Critic starts reviewing. Each run saves its round PNGs and a `conversation.jsonl` transcript in a fresh directory under `output/`. The transcript includes Painter and Critic messages, tool calls and results, and references to the PNGs reviewed by the Critic. Use `--output-dir` to choose another parent folder.

## Design

Agent loop follows a sequential evaluator-optimizer pattern. An initialized loop runs the same order of agents until a set stop goal is met. This pattern was used for the agent loop to have a iterative "self-improving" flow without a user in the loop. 

To get the painter agent working in the wanted guidelines a tool use pattern was utilized. The painter is given a set of drawing tools to make it easier for it create the requested painting. This way hard restrictions could also be made so that the agent for example doesn't draw outside the allotted canvas.

## Painter result review.

See the [latest recorded run](/task3/output/run-20261208174642q38ys1hu/) for the round images and transcript.

The results were surprisingly good. The painter goes mostly into a clear direction with the additions but the critic agent tends to start reworking the same areas again and again instead of stopping the process. This results in a repeating loop where the end result stops improving.

[Best result in my opinion](/task3/output/run-20261208174642q38ys1hu/round-27.png) is not cleared OK by the critic and instead the sun is fully drawn over in the [next iteration](/task3/output/run-20261208174642q38ys1hu/round-28.png).

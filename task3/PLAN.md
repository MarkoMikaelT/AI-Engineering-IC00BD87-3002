## Overview

You will build a multi-agent system using Google's Agent Development Kit (ADK): https://google.github.io/adk-docs/. In this system, two agents collaborate iteratively to produce a digital drawing. A Painter agent draws on a digital canvas, and a Critic agent evaluates the resulting drawing visually and provides actionable feedback to the Painter agent. The agents take turns in rounds: each round consists of the Painter drawing (or refining) the canvas, followed by the Critic reviewing it and suggesting improvements. The Critic decides when to stop.

## Technical Setup

Install Google ADK (pinned version)

ADK is updated frequently, and newer versions may change its API. Use exactly the versions below. ADK requires Python 3.11 or newer.

```bash
python3 --version                      # must be 3.11 or newer
python3 -m venv .venv
source .venv/bin/activate              # Windows: .venv\Scripts\activate
pip install "google-adk==2.14.1" "litellm==1.109.1"
python -c "import google.adk; print(google.adk.__version__)"   # should print 2.14.1
```

Include a `requirements.txt` with these pinned versions in your submission.

Use LiteLLM integration. Url, apikey, etc. will be manually set by user to .env file in project root.

## Framework rules

Use Google ADK. Your implementation must use ADK's agent classes (e.g., `LlmAgent`) and its built-in orchestration (e.g., the workflow agents `LoopAgent` / `SequentialAgent`, or a `Workflow`). Do not use raw API calls or other agent frameworks. The system must be fully agentic.

Note: in ADK 2.14.1, `LoopAgent` prints a `DeprecationWarning` (it will eventually be replaced by `Workflow`). You may still use `LoopAgent` for this assignment: the version is pinned, so it will keep working.

## Task Description

### Build a system with the following two agents:
#### Agent 1: Painter

- The Painter agent produces or modifies a digital drawing on a canvas. It should call tools for drawing pixels on the canvas.
- The Painter creates its drawing based on a given prompt or subject (you choose the subject).
- In subsequent rounds, the Painter receives the Critic's feedback and modifies the drawing accordingly. The Painter must use the feedback to iteratively improve the artwork.
- The drawing must be an actual image file (PNG or similar).

#### Agent 2: Critic

- The Critic agent receives the image produced by the Painter and evaluates it. Since the model is multimodal, the Critic must receive the actual image (not just a textual description) in its input so it can visually assess the drawing.
- The Critic provides structured, actionable feedback: what works well, what should be changed, and specific suggestions for the next iteration.
- The Critic's feedback is passed back to the Painter for the next round.
Round Structure

One round consists of exactly two steps: (1) the Painter produces/updates the drawing, and (2) the Critic reviews the image and provides either feedback or stops the drawing process. Your system must support running multiple rounds. Each round should produce a saved image file so that the progression of the artwork can be observed.

## Requirements

1. Both agents must be implemented as ADK agent instances (e.g., `LlmAgent`) with appropriate instructions that define their roles.
2. Use a digital canvas of size 200x200.
3. The Painter must have at least three different tools at its disposal for drawing pixels on the digital canvas. It is recommended to always draw multiple pixels on the canvas instead of a single pixel. If you draw a single pixel, there will be hardly any progress visible.
4. Choose your own subject to draw and the amount of details in the subject prompt.
5. The Painter and Critic must receive the actual rendered image (using the model's multimodal/vision capability). The Critic must base its feedback on the visual output.
6. The system runs until the Critic stops the drawing process, or until a maximum number of 30 rounds is reached. One round is a cycle of Painter + Critic. Each round's image must be saved so that iterative progress is visible.
7. The rounds must be orchestrated with ADK's built-in mechanisms (e.g., `LoopAgent` or `Workflow`). Do not orchestrate the turns with manual Python loops that bypass the framework (e.g., calling the runner or the agents repeatedly in a `for` loop).
8. Include a README.md with instructions on how to run your solution, the drawing subject you chose (subject prompt), and a brief explanation of your design decisions.

## Iteration Loop

Implement features according to Requirements one by one. Always let user review the implementation is good enough before moving to next step. If a architectural decision is required ask for clarification from user. Keep code structure clear. Dont write unneccesary comments. 
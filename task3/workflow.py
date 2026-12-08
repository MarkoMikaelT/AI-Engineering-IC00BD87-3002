from pathlib import Path

from google.adk.agents import LoopAgent
from google.adk.models.lite_llm import LiteLlm

from canvas import create_canvas
from drawing_agents import create_agents


def create_workflow(
    model: LiteLlm, output_dir: Path, subject: str | None = None
) -> LoopAgent:
    output_dir.mkdir(parents=True, exist_ok=True)
    painter, critic = create_agents(model, create_canvas(), output_dir, subject=subject)
    return LoopAgent(
        name="drawing_rounds",
        sub_agents=[painter, critic],
        max_iterations=30,
    )

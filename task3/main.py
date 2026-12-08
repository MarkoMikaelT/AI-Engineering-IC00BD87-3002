import argparse
import asyncio
from datetime import datetime
import json
from pathlib import Path
from tempfile import mkdtemp
from typing import TYPE_CHECKING, TextIO

from dotenv import dotenv_values

if TYPE_CHECKING:
    from google.adk.agents import LoopAgent


async def run(
    output_dir: Path,
    model_name: str,
    api_base: str | None,
    api_key: str | None,
    subject: str | None = None,
) -> None:
    from google.adk.models.lite_llm import LiteLlm
    from workflow import create_workflow

    model = LiteLlm(model=model_name, api_base=api_base, api_key=api_key)
    workflow = create_workflow(model, output_dir, subject=subject)
    print(f"Saving round images to {output_dir}", flush=True)

    with (output_dir / "conversation.jsonl").open("w", encoding="utf-8", buffering=1) as log:
        await run_session(workflow, log)


async def run_session(workflow: "LoopAgent", log: TextIO) -> None:
    from google.adk.runners import InMemoryRunner
    from google.genai import types

    from drawing_agents import Review

    async with InMemoryRunner(agent=workflow) as runner:
        user_id = "artist"
        session = await runner.session_service.create_session(
            app_name=runner.app_name, user_id=user_id
        )
        kickoff = "Begin drawing the subject."
        log.write(json.dumps({"author": "user", "parts": [{"text": kickoff}]}) + "\n")
        message = types.Content(role="user", parts=[types.Part.from_text(text=kickoff)])
        round_number = 0
        async for event in runner.run_async(
            user_id=user_id, session_id=session.id, new_message=message
        ):
            updates = event.actions.state_delta
            round_number = updates.get("round_number", round_number)
            stage = updates.get("stage")
            if stage == "painting":
                action = "Generating the first image" if round_number == 1 else "Refining the image"
                print(f"Round {round_number:02d}: {action} (Painter)", flush=True)
            elif stage == "reviewing":
                print(f"Round {round_number:02d}: Reviewing the image (Critic)", flush=True)
                log.write(json.dumps({
                    "round": round_number,
                    "author": event.author,
                    "image": f"round-{round_number:02d}.png",
                }) + "\n")

            if event.author in {"painter", "critic"} and event.content and not event.partial:
                parts = [
                    part.model_dump(
                        mode="json",
                        exclude_none=True,
                        include={"text", "function_call", "function_response"},
                    )
                    for part in event.content.parts or []
                    if not part.thought and (part.text or part.function_call or part.function_response)
                ]
                if parts:
                    log.write(json.dumps({
                        "round": round_number,
                        "author": event.author,
                        "parts": parts,
                    }, ensure_ascii=False) + "\n")
            if "review" in updates:
                review = Review.model_validate(updates["review"])
                print(f"Round {round_number:02d}: {review.model_dump_json()}", flush=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Draw and refine an image with Google ADK.")
    parser.add_argument("--output-dir", type=Path, default=Path("output"))
    parser.add_argument("--subject", help='Drawing prompt (default: "Draw a cat.").')
    args = parser.parse_args()
    env_file = Path(__file__).resolve().parents[1] / ".env"
    config = dotenv_values(env_file, interpolate=False)
    model_name = config.get("DRAWING_MODEL")
    if not model_name:
        parser.error(f"Set DRAWING_MODEL in {env_file}.")

    api_base = config.get("DRAWING_API_BASE") or config.get("OPENAI_BASE_URL")
    api_key = config.get("DRAWING_API_KEY") or config.get("OPENAI_API_KEY")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    run_dir = Path(mkdtemp(prefix=f"run-{datetime.now().strftime('%Y%m%d%H%M%S')}", dir=args.output_dir))
    asyncio.run(run(run_dir, model_name, api_base, api_key, subject=args.subject))


if __name__ == "__main__":
    main()

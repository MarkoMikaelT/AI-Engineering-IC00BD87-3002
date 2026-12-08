from pathlib import Path

from google.adk.agents import LlmAgent
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.lite_llm import LiteLlm
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types
from PIL import Image
from pydantic import BaseModel

from canvas import render_png
from drawing_tools import create_drawing_tools


MAX_PAINTER_REQUESTS = 20

# SUBJECT_PROMPT = (
#     "Draw a small red-and-white lighthouse on a rocky headland at dusk. "
#     "Place the lighthouse on the right, with a warm beam pointing left over "
#     "the dark blue sea. Add a low crescent moon and a few short wave crests. "
#     "Use flat colors and bold silhouettes so the lighthouse and beam read "
#     "clearly at 200 by 200 pixels."
# )
DEFAULT_SUBJECT_PROMPT = "Draw a cat."

class Review(BaseModel):
    strengths: list[str]
    issues: list[str]
    next_edits: list[str]
    stop: bool


def create_agents(
    model: LiteLlm, canvas: Image.Image, output_dir: Path, subject: str | None = None
) -> tuple[LlmAgent, LlmAgent]:
    subject_prompt = DEFAULT_SUBJECT_PROMPT if subject is None else subject
    seen_canvases: set[bytes] = set()

    def start_painting(callback_context: CallbackContext) -> None:
        seen_canvases.clear()
        round_number = callback_context.state.get("round_number", 0) + 1
        callback_context.state["round_number"] = round_number
        callback_context.state["stage"] = "painting"

    def start_review(callback_context: CallbackContext) -> None:
        round_number = callback_context.state["round_number"]
        (output_dir / f"round-{round_number:02d}.png").write_bytes(render_png(canvas))
        callback_context.state["stage"] = "reviewing"

    def attach_canvas(
        callback_context: CallbackContext, llm_request: LlmRequest
    ) -> LlmResponse | None:
        png = render_png(canvas)
        if callback_context.agent_name == "painter":
            reason = None
            if png in seen_canvases:
                reason = "The canvas returned to a state already seen this turn."
            elif len(seen_canvases) >= MAX_PAINTER_REQUESTS:
                reason = "The Painter reached its model request limit for this turn."
            if reason:
                return LlmResponse(
                    content=types.Content(
                        role="model",
                        parts=[types.Part.from_text(text=f"{reason} Sending the current canvas to the Critic.")],
                    )
                )
            seen_canvases.add(png)

        parts = [
            types.Part.from_text(text="Current canvas after all completed drawing commands"),
            types.Part.from_bytes(data=png, mime_type="image/png"),
        ]
        review = callback_context.state.get("review")
        if callback_context.agent_name == "painter" and review:
            parts.append(
                types.Part.from_text(
                    text="Latest Critic review:\n" + Review.model_validate(review).model_dump_json()
                )
            )
        llm_request.contents.append(
            types.Content(
                role="user",
                parts=parts,
            )
        )
        return None

    def stop_if_approved(callback_context: CallbackContext) -> None:
        review = Review.model_validate(callback_context.state["review"])
        if review.stop:
            callback_context.state["approved"] = True
            callback_context.actions.escalate = True

    painter = LlmAgent(
        name="painter",
        model=model,
        tools=create_drawing_tools(canvas),
        before_agent_callback=start_painting,
        before_model_callback=attach_canvas,
        static_instruction=(
            """
            You are the Painter. 
            Inspect the current rendered canvas and use drawing tools to depict the requested subject. 
            Coordinates run from 0 to 199, with (0, 0) in the top-left corner. Use #RRGGBB colors. 
            In later rounds, use the Critic's feedback to refine the existing drawing.
            Always start from background elements and work up from there.
            Preserve the parts that already work. 
            Each request shows the canvas after your latest edits. 
            Check it before drawing again. 
            Apply each planned edit once and finish with a short summary when the requested changes are visible.   
            """
            + f"\n\nSubject\n{subject_prompt}"
        ),
    )
    critic = LlmAgent(
        name="critic",
        model=model,
        include_contents="none",
        output_schema=Review,
        output_key="review",
        before_agent_callback=start_review,
        before_model_callback=attach_canvas,
        after_agent_callback=stop_if_approved,
        static_instruction=(
            """
            You are the Critic. Inspect the rendered canvas and evaluate it against the requested subject. 
            Set stop to true when the drawing conveys the subject and further edits would offer little improvement.
            Report what needs to change, with clear instructions what should be added or removed.
            Instructions should simply state where, what color, what shape should be used.
            Always start from background elements and work up from there.
            Request a single clear change. Do not request single pixel changes.
            Painter has the following tools available draw_line, fill_square, fill_ellipse, fill_polygon.
            """
            + f"\n\nSubject\n{subject_prompt}"
        ),
    )
    return painter, critic


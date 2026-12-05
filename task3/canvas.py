from io import BytesIO

from PIL import Image


CANVAS_SIZE = (200, 200)


def create_canvas() -> Image.Image:
    return Image.new("RGB", CANVAS_SIZE, "white")


def render_png(canvas: Image.Image) -> bytes:
    with BytesIO() as buffer:
        canvas.save(buffer, format="PNG")
        return buffer.getvalue()

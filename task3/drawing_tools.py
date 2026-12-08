from PIL import Image, ImageDraw


def create_drawing_tools(canvas: Image.Image):
    draw = ImageDraw.Draw(canvas)
    canvas_width, canvas_height = canvas.size
    bounds_error = (
        "Keep the entire drawing on the canvas. "
        f"Valid coordinates are x=0 to {canvas_width - 1} and "
        f"y=0 to {canvas_height - 1}."
    )

    def point_is_on_canvas(x: int, y: int) -> bool:
        return 0 <= x < canvas_width and 0 <= y < canvas_height

    def draw_line(
        x1: int, y1: int, x2: int, y2: int, color: str, width: int
    ) -> str:
        """Draw a line using a #RRGGBB color. Its full pixel width must fit on the canvas."""
        max_width = max(canvas_width, canvas_height)
        if not 1 <= width <= max_width:
            return f"Width must be between 1 and {max_width} pixels."
        if not (point_is_on_canvas(x1, y1) and point_is_on_canvas(x2, y2)):
            return bounds_error

        if width > 1:
            # Give Pillow room to rasterize the full stroke so any overflow is visible.
            padding = width
            stroke = Image.new(
                "1", (canvas_width + 2 * padding, canvas_height + 2 * padding)
            )
            ImageDraw.Draw(stroke).line(
                (x1 + padding, y1 + padding, x2 + padding, y2 + padding),
                fill=1,
                width=width,
            )
            bounds = stroke.getbbox()
            if bounds is None:
                return "The line did not cover any pixels."
            left, top, right, bottom = bounds
            if (
                left < padding
                or top < padding
                or right > padding + canvas_width
                or bottom > padding + canvas_height
            ):
                return bounds_error

        draw.line((x1, y1, x2, y2), fill=color, width=width)
        return "Line drawn."

    def fill_ellipse(x1: int, y1: int, x2: int, y2: int, color: str) -> str:
        """Fill an ellipse in the given top-left to bottom-right box."""
        if x1 > x2 or y1 > y2:
            return "Provide the top-left corner first."
        if not (point_is_on_canvas(x1, y1) and point_is_on_canvas(x2, y2)):
            return bounds_error
        draw.ellipse((x1, y1, x2, y2), fill=color)
        return "Ellipse drawn."

    def fill_polygon(points: list[list[int]], color: str) -> str:
        """Fill a polygon defined by three or more ordered [x, y] points."""
        if len(points) < 3 or any(len(point) != 2 for point in points):
            return "Provide at least three [x, y] points."
        if any(not point_is_on_canvas(x, y) for x, y in points):
            return bounds_error
        draw.polygon([tuple(point) for point in points], fill=color)
        return "Polygon drawn."

    def fill_square(x: int, y: int, size: int, color: str) -> str:
        """Fill a square from top-left (x, y) with a side length in pixels and a #RRGGBB color."""
        if size < 1:
            return "Size must be at least 1 pixel."
        right, bottom = x + size - 1, y + size - 1
        if not (point_is_on_canvas(x, y) and point_is_on_canvas(right, bottom)):
            return bounds_error
        draw.rectangle((x, y, right, bottom), fill=color)
        return "Square drawn."

    return [draw_line, fill_ellipse, fill_square, fill_polygon]

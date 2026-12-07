from PIL import Image, ImageDraw


def create_drawing_tools(canvas: Image.Image):
    draw = ImageDraw.Draw(canvas)

    def draw_line(
        x1: int, y1: int, x2: int, y2: int, color: str, width: int
    ) -> str:
        """Draw a line between two points using a #RRGGBB color and pixel width."""
        if not 1 <= width <= max(canvas.size):
            return "Width must be between 1 and 200 pixels."
        draw.line((x1, y1, x2, y2), fill=color, width=width)
        return "Line drawn."

    def fill_ellipse(x1: int, y1: int, x2: int, y2: int, color: str) -> str:
        """Fill an ellipse in the given top-left to bottom-right box."""
        if x1 > x2 or y1 > y2:
            return "Provide the top-left corner first."
        draw.ellipse((x1, y1, x2, y2), fill=color)
        return "Ellipse drawn."

    def fill_polygon(points: list[list[int]], color: str) -> str:
        """Fill a polygon defined by three or more ordered [x, y] points."""
        if len(points) < 3 or any(len(point) != 2 for point in points):
            return "Provide at least three [x, y] points."
        draw.polygon([tuple(point) for point in points], fill=color)
        return "Polygon drawn."

    def fill_square(x: int, y: int, size: int, color: str) -> str:
        """Fill a square from top-left (x, y) with a side length in pixels and a #RRGGBB color."""
        if size < 1:
            return "Size must be at least 1 pixel."
        draw.rectangle((x, y, x + size - 1, y + size - 1), fill=color)
        return "Square drawn."

    return [draw_line, fill_ellipse, fill_square, fill_polygon]

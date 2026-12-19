from __future__ import annotations

import calendar
import datetime as dt
import math
from pathlib import Path

CM = 72 / 2.54
CARD_W = 10 * CM
CARD_H = 7 * CM
PAGE_W = 29.7 * CM
PAGE_H = 21 * CM
TITLE_H = 20
WEEKDAY_H = 14
ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "calendrier-2027.pdf"

MONTHS = [
    "janvier",
    "février",
    "mars",
    "avril",
    "mai",
    "juin",
    "juillet",
    "août",
    "septembre",
    "octobre",
    "novembre",
    "décembre",
]
WEEKDAYS = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

DARK = "#26352a"
GRAY = "#777777"
WHITE = "#ffffff"
BANNER_COLORS = {
    1: "#e3f2fd",
    2: "#ede7f6",
    3: "#e8f5e9",
    4: "#fce4ec",
    5: "#fff9c4",
    6: "#fff3e0",
    7: "#ffe0b2",
    8: "#e0f2f1",
    9: "#f9fbe7",
    10: "#ffccbc",
    11: "#e8eaf6",
    12: "#e0f7fa",
}
BLUE = "#3288c9"
LIGHT_BLUE = "#bfe8ff"
ORANGE = "#ed8b2d"
YELLOW = "#ffd94a"
PINK = "#ef75a9"
PURPLE = "#9b6bc1"
GREEN = "#4d9b47"
LIGHT_GREEN = "#9ed36a"
BROWN = "#8a5a36"
RED = "#d94b4b"
BLACK = "#222222"


def number(value: float) -> str:
    return f"{value:.2f}"


def color_values(value: str) -> tuple[float, float, float]:
    value = value.lstrip("#")
    return tuple(int(value[index:index + 2], 16) / 255 for index in (0, 2, 4))


def color_command(value: str, stroke: bool = False) -> str:
    red, green, blue = color_values(value)
    operator = "RG" if stroke else "rg"
    return f"{red:.3f} {green:.3f} {blue:.3f} {operator}"


def escape_text(value: str) -> str:
    result = []
    for byte in value.encode("cp1252", "replace"):
        if byte in (40, 41, 92):
            result.append("\\" + chr(byte))
        elif 32 <= byte <= 126:
            result.append(chr(byte))
        else:
            result.append(f"\\{byte:03o}")
    return "".join(result)


class PdfCanvas:
    def __init__(self) -> None:
        self.parts: list[str] = []

    def paint(self, fill: str | None, stroke: str | None, width: float) -> str:
        if fill is not None:
            self.parts.append(color_command(fill))
        if stroke is not None:
            self.parts.append(color_command(stroke, True))
            self.parts.append(f"{width:.2f} w")
        if fill is not None and stroke is not None:
            return "B"
        if fill is not None:
            return "f"
        return "S"

    def rect(self, x: float, y: float, width: float, height: float, fill: str | None = None, stroke: str | None = None, line_width: float = 0.5) -> None:
        self.parts.append(f"{number(x)} {number(y)} {number(width)} {number(height)} re")
        self.parts.append(self.paint(fill, stroke, line_width))

    def line(self, x1: float, y1: float, x2: float, y2: float, color: str, width: float = 0.8) -> None:
        self.parts.append(color_command(color, True))
        self.parts.append(f"{width:.2f} w")
        self.parts.append(f"{number(x1)} {number(y1)} m {number(x2)} {number(y2)} l S")

    def polygon(self, points: list[tuple[float, float]], fill: str | None = None, stroke: str | None = None, line_width: float = 0.5) -> None:
        if not points:
            return
        commands = [f"{number(points[0][0])} {number(points[0][1])} m"]
        commands.extend(f"{number(x)} {number(y)} l" for x, y in points[1:])
        commands.append("h")
        self.parts.extend(commands)
        self.parts.append(self.paint(fill, stroke, line_width))

    def ellipse(self, cx: float, cy: float, rx: float, ry: float, fill: str | None = None, stroke: str | None = None, line_width: float = 0.5) -> None:
        k = 0.5522847498
        commands = [f"{number(cx + rx)} {number(cy)} m"]
        curves = [
            (cx + rx, cy + k * ry, cx + k * rx, cy + ry, cx, cy + ry),
            (cx - k * rx, cy + ry, cx - rx, cy + k * ry, cx - rx, cy),
            (cx - rx, cy - k * ry, cx - k * rx, cy - ry, cx, cy - ry),
            (cx + k * rx, cy - ry, cx + rx, cy - k * ry, cx + rx, cy),
        ]
        for x1, y1, x2, y2, x3, y3 in curves:
            commands.append(f"{number(x1)} {number(y1)} {number(x2)} {number(y2)} {number(x3)} {number(y3)} c")
        commands.append("h")
        self.parts.extend(commands)
        self.parts.append(self.paint(fill, stroke, line_width))

    def circle(self, cx: float, cy: float, radius: float, fill: str | None = None, stroke: str | None = None, line_width: float = 0.5) -> None:
        self.ellipse(cx, cy, radius, radius, fill, stroke, line_width)

    def text(self, x: float, y: float, value: str, size: float, font: str = "F1", color: str = BLACK) -> None:
        self.parts.append("BT")
        self.parts.append(f"/{font} {size:.2f} Tf")
        self.parts.append(color_command(color))
        self.parts.append(f"1 0 0 1 {number(x)} {number(y)} Tm")
        self.parts.append(f"({escape_text(value)}) Tj")
        self.parts.append("ET")

    def text_center(self, cx: float, y: float, value: str, size: float, font: str = "F1", color: str = BLACK) -> None:
        factor = 0.56 if font == "F2" else 0.50
        width = len(value) * size * factor
        self.text(cx - width / 2, y, value, size, font, color)

    def stream(self) -> bytes:
        return ("\n".join(self.parts) + "\n").encode("ascii")


def icon_snowflake(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    for angle in range(0, 360, 60):
        radians = math.radians(angle)
        dx = math.cos(radians)
        dy = math.sin(radians)
        canvas.line(cx + dx * size * 0.10, cy + dy * size * 0.10, cx + dx * size * 0.45, cy + dy * size * 0.45, BLUE, 0.8)
        bx = cx + dx * size * 0.29
        by = cy + dy * size * 0.29
        for branch in (-35, 35):
            branch_radians = math.radians(angle + branch)
            canvas.line(bx, by, bx + math.cos(branch_radians) * size * 0.13, by + math.sin(branch_radians) * size * 0.13, BLUE, 0.6)
    canvas.circle(cx, cy, size * 0.07, WHITE, BLUE, 0.5)


def icon_snowman(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.ellipse(cx, cy - size * 0.16, size * 0.28, size * 0.30, WHITE, GRAY, 0.6)
    canvas.circle(cx, cy + size * 0.25, size * 0.20, WHITE, GRAY, 0.6)
    canvas.circle(cx - size * 0.07, cy + size * 0.30, size * 0.025, BLACK)
    canvas.circle(cx + size * 0.07, cy + size * 0.30, size * 0.025, BLACK)
    canvas.polygon([(cx, cy + size * 0.23), (cx + size * 0.15, cy + size * 0.20), (cx, cy + size * 0.18)], ORANGE, ORANGE, 0.3)
    canvas.circle(cx, cy - size * 0.08, size * 0.025, BLACK)
    canvas.circle(cx, cy - size * 0.22, size * 0.025, BLACK)
    canvas.line(cx - size * 0.25, cy - size * 0.05, cx - size * 0.43, cy + size * 0.10, BROWN, 0.6)
    canvas.line(cx + size * 0.25, cy - size * 0.05, cx + size * 0.43, cy + size * 0.10, BROWN, 0.6)


def icon_star(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    points = []
    for index in range(10):
        angle = math.radians(-90 + index * 36)
        radius = size * (0.45 if index % 2 == 0 else 0.20)
        points.append((cx + math.cos(angle) * radius, cy + math.sin(angle) * radius))
    canvas.polygon(points, YELLOW, ORANGE, 0.6)


def icon_flower(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.line(cx, cy - size * 0.45, cx, cy + size * 0.05, GREEN, 0.9)
    canvas.ellipse(cx - size * 0.12, cy - size * 0.25, size * 0.15, size * 0.07, LIGHT_GREEN, GREEN, 0.4)
    petal_cx = cx
    petal_cy = cy + size * 0.18
    for index in range(5):
        angle = math.radians(index * 72 - 90)
        canvas.circle(petal_cx + math.cos(angle) * size * 0.22, petal_cy + math.sin(angle) * size * 0.22, size * 0.16, PINK, RED, 0.4)
    canvas.circle(petal_cx, petal_cy, size * 0.14, YELLOW, ORANGE, 0.4)


def icon_sprout(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.line(cx, cy - size * 0.42, cx, cy + size * 0.28, GREEN, 1.0)
    canvas.ellipse(cx - size * 0.16, cy + size * 0.10, size * 0.20, size * 0.10, LIGHT_GREEN, GREEN, 0.5)
    canvas.ellipse(cx + size * 0.16, cy + size * 0.25, size * 0.20, size * 0.10, LIGHT_GREEN, GREEN, 0.5)


def icon_butterfly(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.ellipse(cx - size * 0.18, cy + size * 0.12, size * 0.20, size * 0.25, PINK, PURPLE, 0.5)
    canvas.ellipse(cx + size * 0.18, cy + size * 0.12, size * 0.20, size * 0.25, PURPLE, PINK, 0.5)
    canvas.ellipse(cx - size * 0.14, cy - size * 0.16, size * 0.15, size * 0.18, ORANGE, RED, 0.4)
    canvas.ellipse(cx + size * 0.14, cy - size * 0.16, size * 0.15, size * 0.18, YELLOW, ORANGE, 0.4)
    canvas.line(cx, cy - size * 0.30, cx, cy + size * 0.30, BLACK, 1.0)
    canvas.line(cx, cy + size * 0.28, cx - size * 0.12, cy + size * 0.43, BLACK, 0.5)
    canvas.line(cx, cy + size * 0.28, cx + size * 0.12, cy + size * 0.43, BLACK, 0.5)


def icon_sun(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    for angle in range(0, 360, 45):
        radians = math.radians(angle)
        canvas.line(cx + math.cos(radians) * size * 0.34, cy + math.sin(radians) * size * 0.34, cx + math.cos(radians) * size * 0.47, cy + math.sin(radians) * size * 0.47, ORANGE, 0.8)
    canvas.circle(cx, cy, size * 0.27, YELLOW, ORANGE, 0.7)


def icon_ice_cream(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.polygon([(cx - size * 0.25, cy - size * 0.05), (cx + size * 0.25, cy - size * 0.05), (cx, cy - size * 0.48)], "#d9a05b", BROWN, 0.6)
    canvas.circle(cx, cy + size * 0.16, size * 0.28, PINK, RED, 0.6)
    canvas.circle(cx - size * 0.10, cy + size * 0.30, size * 0.15, WHITE, GRAY, 0.4)


def icon_leaf(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.ellipse(cx, cy + size * 0.05, size * 0.42, size * 0.24, ORANGE, BROWN, 0.6)
    canvas.line(cx - size * 0.35, cy - size * 0.02, cx + size * 0.35, cy + size * 0.12, BROWN, 0.5)
    canvas.line(cx - size * 0.35, cy - size * 0.02, cx - size * 0.48, cy - size * 0.28, BROWN, 0.8)


def icon_mushroom(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.rect(cx - size * 0.12, cy - size * 0.42, size * 0.24, size * 0.38, WHITE, BROWN, 0.5)
    canvas.ellipse(cx, cy + size * 0.12, size * 0.45, size * 0.25, RED, BROWN, 0.6)
    canvas.circle(cx - size * 0.20, cy + size * 0.17, size * 0.05, WHITE)
    canvas.circle(cx + size * 0.14, cy + size * 0.22, size * 0.06, WHITE)
    canvas.circle(cx + size * 0.02, cy + size * 0.05, size * 0.04, WHITE)


def icon_pumpkin(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.ellipse(cx, cy - size * 0.05, size * 0.42, size * 0.34, ORANGE, BROWN, 0.6)
    canvas.ellipse(cx, cy - size * 0.05, size * 0.18, size * 0.34, None, "#c56d22", 0.5)
    canvas.ellipse(cx, cy - size * 0.05, size * 0.32, size * 0.34, None, "#c56d22", 0.4)
    canvas.rect(cx - size * 0.05, cy + size * 0.25, size * 0.10, size * 0.20, GREEN, BROWN, 0.4)


def icon_pine(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.rect(cx - size * 0.07, cy - size * 0.45, size * 0.14, size * 0.20, BROWN, BROWN, 0.4)
    canvas.polygon([(cx, cy + size * 0.45), (cx - size * 0.28, cy + size * 0.05), (cx + size * 0.28, cy + size * 0.05)], GREEN, DARK, 0.5)
    canvas.polygon([(cx, cy + size * 0.20), (cx - size * 0.38, cy - size * 0.18), (cx + size * 0.38, cy - size * 0.18)], GREEN, DARK, 0.5)
    canvas.polygon([(cx, cy - size * 0.02), (cx - size * 0.45, cy - size * 0.35), (cx + size * 0.45, cy - size * 0.35)], GREEN, DARK, 0.5)


def icon_gift(canvas: PdfCanvas, cx: float, cy: float, size: float) -> None:
    canvas.rect(cx - size * 0.35, cy - size * 0.35, size * 0.70, size * 0.55, PURPLE, DARK, 0.6)
    canvas.rect(cx - size * 0.40, cy + size * 0.12, size * 0.80, size * 0.14, PINK, DARK, 0.5)
    canvas.line(cx, cy - size * 0.35, cx, cy + size * 0.26, YELLOW, 1.2)
    canvas.ellipse(cx - size * 0.13, cy + size * 0.34, size * 0.15, size * 0.10, YELLOW, ORANGE, 0.4)
    canvas.ellipse(cx + size * 0.13, cy + size * 0.34, size * 0.15, size * 0.10, YELLOW, ORANGE, 0.4)


ICON_FUNCTIONS = {
    "snowflake": icon_snowflake,
    "snowman": icon_snowman,
    "star": icon_star,
    "flower": icon_flower,
    "sprout": icon_sprout,
    "butterfly": icon_butterfly,
    "sun": icon_sun,
    "ice_cream": icon_ice_cream,
    "leaf": icon_leaf,
    "mushroom": icon_mushroom,
    "pumpkin": icon_pumpkin,
    "pine": icon_pine,
    "gift": icon_gift,
}

MONTH_MOTIFS = {
    1: ["snowflake", "snowman", "star", "pine"],
    2: ["snowflake", "snowman", "star", "gift"],
    3: ["flower", "sprout", "butterfly", "sun"],
    4: ["flower", "butterfly", "sprout", "sun"],
    5: ["flower", "butterfly", "sprout", "sun"],
    6: ["sun", "ice_cream", "flower", "butterfly"],
    7: ["sun", "ice_cream", "flower", "butterfly"],
    8: ["sun", "ice_cream", "flower", "butterfly"],
    9: ["leaf", "mushroom", "pumpkin", "sun"],
    10: ["leaf", "pumpkin", "mushroom", "star"],
    11: ["leaf", "mushroom", "snowflake", "star"],
    12: ["pine", "star", "snowman", "gift"],
}


def month_data(month: int) -> dict:
    first_weekday, days_in_month = calendar.monthrange(2027, month)
    weeks = max(5, math.ceil((first_weekday + days_in_month) / 7))
    cells = [None] * first_weekday + list(range(1, days_in_month + 1))
    cells.extend([None] * (weeks * 7 - len(cells)))
    return {
        "month": month,
        "name": MONTHS[month - 1],
        "first_weekday": first_weekday,
        "days": days_in_month,
        "weeks": weeks,
        "cells": cells,
    }


def validate_months() -> list[dict]:
    months = [month_data(month) for month in range(1, 13)]
    assert dt.date(2027, 1, 1).weekday() == 4
    assert sum(month["days"] for month in months) == 365
    assert [month["weeks"] for month in months] == [5, 5, 5, 5, 6, 5, 5, 6, 5, 5, 5, 5]
    for month in months:
        dates = [value for value in month["cells"] if value is not None]
        assert dates == list(range(1, month["days"] + 1))
        for index, value in enumerate(month["cells"]):
            if value is not None:
                assert index % 7 == (month["first_weekday"] + value - 1) % 7
        empty_count = month["cells"].count(None)
        assert empty_count >= 4
    return months


def drawing_indices(cells: list[int | None]) -> list[int]:
    empty = [index for index, value in enumerate(cells) if value is None]
    if len(empty) == 4:
        return empty
    positions = [round(index * (len(empty) - 1) / 3) for index in range(4)]
    return [empty[position] for position in positions]


def draw_card(canvas: PdfCanvas, month: dict, x: float, y: float) -> None:
    grid_x = x + 3
    grid_bottom = y + 3
    grid_top = y + CARD_H - TITLE_H - WEEKDAY_H
    grid_w = CARD_W - 6
    grid_h = grid_top - grid_bottom
    col_w = grid_w / 7
    row_h = grid_h / month["weeks"]

    banner_color = BANNER_COLORS[month["month"]]
    canvas.rect(x + 1, y + CARD_H - TITLE_H + 1, CARD_W - 2, TITLE_H - 2, banner_color, DARK, 0.5)
    canvas.text(x + 6, y + CARD_H - TITLE_H + 6, f"{month['name']} 2027", 11, "F2", DARK)
    canvas.rect(x + 1, grid_top, CARD_W - 2, WEEKDAY_H, banner_color, DARK, 0.5)

    for column, weekday in enumerate(WEEKDAYS):
        canvas.text_center(grid_x + column * col_w + col_w / 2, grid_top + 4, weekday, 5.5, "F2", DARK)

    drawing_cells = set(drawing_indices(month["cells"]))
    motifs = MONTH_MOTIFS[month["month"]]
    motif_by_cell = {cell: motifs[index] for index, cell in enumerate(sorted(drawing_cells))}

    for index, value in enumerate(month["cells"]):
        row, column = divmod(index, 7)
        cell_x = grid_x + column * col_w
        cell_y = grid_top - (row + 1) * row_h
        canvas.rect(cell_x, cell_y, col_w, row_h, None, GRAY, 0.35)
        if value is not None:
            canvas.text(cell_x + 3, cell_y + row_h - 9, str(value), 7, "F1", BLACK)
        elif index in motif_by_cell:
            icon_size = min(col_w, row_h) * 0.68
            ICON_FUNCTIONS[motif_by_cell[index]](canvas, cell_x + col_w / 2, cell_y + row_h / 2, icon_size)

    canvas.rect(x, y, CARD_W, CARD_H, None, DARK, 0.8)


def draw_page(canvas: PdfCanvas, months: list[dict]) -> None:
    gap = CM
    total_w = 2 * CARD_W + gap
    total_h = 2 * CARD_H + gap
    start_x = (PAGE_W - total_w) / 2
    start_y = (PAGE_H - total_h) / 2
    positions = [
        (start_x, start_y + CARD_H + gap),
        (start_x + CARD_W + gap, start_y + CARD_H + gap),
        (start_x, start_y),
        (start_x + CARD_W + gap, start_y),
    ]
    for month, (x, y) in zip(months, positions):
        draw_card(canvas, month, x, y)


def write_pdf(canvases: list[PdfCanvas], path: Path) -> None:
    objects: dict[int, bytes] = {}
    page_ids = []
    content_streams = []
    next_id = 5
    for canvas in canvases:
        page_id = next_id
        content_id = next_id + 1
        next_id += 2
        page_ids.append(page_id)
        content_streams.append((content_id, canvas.stream()))
    info_id = next_id

    objects[1] = b"<< /Type /Catalog /Pages 2 0 R >>"
    kids = " ".join(f"{page_id} 0 R" for page_id in page_ids)
    objects[2] = f"<< /Type /Pages /Kids [{kids}] /Count {len(page_ids)} >>".encode("ascii")
    objects[3] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>"
    objects[4] = b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>"

    for page_id, (content_id, stream) in zip(page_ids, content_streams):
        objects[content_id] = f"<< /Length {len(stream)} >>\nstream\n".encode("ascii") + stream + b"endstream"
        objects[page_id] = (
            f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {PAGE_W:.2f} {PAGE_H:.2f}] "
            f"/Resources << /Font << /F1 3 0 R /F2 4 0 R >> >> /Contents {content_id} 0 R >>"
        ).encode("ascii")

    objects[info_id] = f"<< /Title ({escape_text('Calendrier 2027')}) /Subject ({escape_text('12 cartes mensuelles de 10 x 7 cm')}) >>".encode("ascii")
    max_id = max(objects)
    output = bytearray(b"%PDF-1.4\n")
    offsets = [0] * (max_id + 1)
    for object_id in range(1, max_id + 1):
        offsets[object_id] = len(output)
        output.extend(f"{object_id} 0 obj\n".encode("ascii"))
        output.extend(objects[object_id])
        output.extend(b"\nendobj\n")
    xref_position = len(output)
    output.extend(f"xref\n0 {max_id + 1}\n".encode("ascii"))
    output.extend(b"0000000000 65535 f \n")
    for object_id in range(1, max_id + 1):
        output.extend(f"{offsets[object_id]:010d} 00000 n \n".encode("ascii"))
    output.extend(
        f"trailer\n<< /Size {max_id + 1} /Root 1 0 R /Info {info_id} 0 R >>\nstartxref\n{xref_position}\n%%EOF\n".encode("ascii")
    )
    path.write_bytes(output)


def main() -> None:
    months = validate_months()
    canvases = []
    for start in range(0, 12, 4):
        canvas = PdfCanvas()
        draw_page(canvas, months[start:start + 4])
        canvases.append(canvas)
    write_pdf(canvases, OUTPUT)
    for month in months:
        weekday = WEEKDAYS[month["first_weekday"]].lower()
        print(f"{month['name']}: {month['days']} jours, commence {weekday}, {month['weeks']} semaines, 4 dessins")
    data = OUTPUT.read_bytes()
    assert data.startswith(b"%PDF-1.4")
    assert data.count(b"/Type /Page ") == 3
    assert data.count(b"/MediaBox") == 3
    print(f"PDF généré: {OUTPUT} ({len(data)} octets, 3 planches A4 paysage)")


if __name__ == "__main__":
    main()

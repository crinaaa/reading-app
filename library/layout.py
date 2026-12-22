"""Works out where every book goes in the bookcase drawing.

Only arithmetic here: no database and no HTML. The template turns the numbers
into SVG. Change the constants to change the furniture.
"""

from dataclasses import dataclass, field
from textwrap import wrap
from zlib import crc32

# All sizes are in SVG units. The browser scales the drawing to fit the screen.
CASE_WIDTH = 480
SIDE = 16           # thickness of the case's sides and top
PLANK = 12          # thickness of a shelf board
SHELF_HEIGHT = 172  # space between two boards
SHELF_WIDTH = CASE_WIDTH - 2 * SIDE
SHELVES_PER_CASE = 4
CASE_HEIGHT = SIDE + SHELVES_PER_CASE * (SHELF_HEIGHT + PLANK)

RIBBON_SPACE = 10   # kept free of text on books with a bookmark ribbon
THINNEST, THICKEST = 20, 58
TWO_LINES_FROM = 32  # books at least this thick get two lines of title
USUAL_PAGES = 300   # used when the reader hasn't entered a page count
LETTER_WIDTH = 0.55  # average letter width, as a part of the font size
DECORATION_WIDTH = 96
DECORATIONS = ["plant", "bear", "lamp"]

# Soft colours, light enough for dark titles.
COLOURS = [
    "#c48f9b", "#cfa285", "#cbb57a", "#abb582", "#8cb092",
    "#83b0ac", "#88aacb", "#98a1d0", "#ad97c9", "#bf93b5",
]


@dataclass
class Spine:
    """One book, seen from the side."""

    book_id: int
    title: str
    lines: list     # the title, wrapped and shortened to fit
    font_size: int
    width: int
    height: int
    colour: int     # position in COLOURS
    bands: bool     # decorative lines
    ribbon: int     # bookmark length, 0 for finished books
    faded: bool = False
    x: int = 0
    y: int = 0

    @property
    def fill(self):
        return COLOURS[self.colour]

    @property
    def middle_x(self):
        """The middle of the space for the title, which is beside the ribbon."""
        space = self.width - (RIBBON_SPACE if self.ribbon else 0)
        return self.x + space // 2

    @property
    def middle_y(self):
        return self.y + self.height // 2

    @property
    def placed_lines(self):
        """Each line of the title with its distance from the middle of the spine."""
        # The drawing is turned sideways, so a negative distance is the right side.
        offsets = [-8, 8] if len(self.lines) == 2 else [0]
        return list(zip(self.lines, offsets))

    @property
    def ribbon_x(self):
        return self.x + self.width - RIBBON_SPACE + 2


@dataclass
class Shelf:
    y: int = 0      # top of the board that the books stand on
    used: int = 0   # width already filled
    spines: list = field(default_factory=list)
    decoration: str = ""

    @property
    def decoration_x(self):
        return SIDE + SHELF_WIDTH - DECORATION_WIDTH


def make_spine(book_id, title, pages=None, percent=None):
    """percent is the reading progress, or None for a finished book."""
    # The title decides colour and height, so a book always looks the same.
    # Python's own hash() changes every time the program starts; crc32 doesn't.
    number = crc32(title.encode())

    width = 10 + (pages or USUAL_PAGES) // 14
    width = max(THINNEST, min(THICKEST, width))
    height = 122 + (number // 16) % 36
    font_size = 11 if width < 26 else 13

    room = int((height - 26) / (font_size * LETTER_WIDTH))  # letters per line
    title_space = width - (0 if percent is None else RIBBON_SPACE)
    max_lines = 2 if title_space >= TWO_LINES_FROM else 1
    lines = wrap(title, room, max_lines=max_lines, placeholder="…")

    return Spine(
        book_id=book_id, title=title, lines=lines, font_size=font_size,
        width=width, height=height, colour=number % len(COLOURS),
        bands=(number // 600) % 2 == 0,
        ribbon=0 if percent is None else 14 + (height - 24) * percent // 100,
    )


def arrange(spines):
    """Fill shelves from left to right, and return a list of bookcases.

    This is the greedy "next fit" method: when a book doesn't fit, start a new
    shelf. It may waste a little space, but it keeps the books in order.
    """
    shelves = [Shelf()]
    for spine in spines:
        if shelves[-1].used + spine.width > SHELF_WIDTH:
            shelves.append(Shelf())
        shelf = shelves[-1]
        spine.x = SIDE + shelf.used
        shelf.spines.append(spine)
        shelf.used += spine.width

    # A bookcase always has all its shelves, even if some are empty.
    while len(shelves) % SHELVES_PER_CASE:
        shelves.append(Shelf())

    for number, shelf in enumerate(shelves):
        row = number % SHELVES_PER_CASE
        shelf.y = SIDE + row * (SHELF_HEIGHT + PLANK) + SHELF_HEIGHT
        for spine in shelf.spines:
            spine.y = shelf.y - spine.height
        if shelf.used + DECORATION_WIDTH <= SHELF_WIDTH:
            shelf.decoration = DECORATIONS[number % len(DECORATIONS)]

    return [
        shelves[start:start + SHELVES_PER_CASE]
        for start in range(0, len(shelves), SHELVES_PER_CASE)
    ]

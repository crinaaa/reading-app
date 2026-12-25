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

# The carved top and the feet are drawn outside the case itself.
CROWN, FEET, OVERHANG = 80, 34, 12
VIEW_BOX = f"{-OVERHANG} {-CROWN} {CASE_WIDTH + 2 * OVERHANG} {CROWN + CASE_HEIGHT + FEET}"
CORNICE_WIDTH = CASE_WIDTH + 20
RIGHT_POST = CASE_WIDTH - SIDE
FLUTE_END = CASE_HEIGHT - 14

RIBBON_SPACE = 10   # kept free of text on books with a bookmark ribbon
THINNEST, THICKEST = 20, 58
TWO_LINES_FROM = 32  # books at least this thick get two lines of title
USUAL_PAGES = 300   # used when the reader hasn't entered a page count
LETTER_WIDTH = 0.48  # average letter width, as a part of the font size
DECORATION_WIDTH = 96
DECORATIONS = ["candle", "globe", "hourglass"]
TRIM = 20            # kept free of text at both ends, for the gold lines

# Old leather, dark enough for gold titles. In rainbow order, for "Sort by colour".
COLOURS = [
    "#702b2f", "#7e4427", "#72562a", "#525630", "#2f5140",
    "#2a4f54", "#30446f", "#433c70", "#5d3558", "#45372f",
]

# How the back of a book is decorated.
BINDINGS = ["lines", "bands", "label", "star"]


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
    binding: str    # one of BINDINGS
    ribbon: int     # bookmark length, 0 for finished books
    faded: bool = False
    x: int = 0
    y: int = 0

    @property
    def fill(self):
        return COLOURS[self.colour]

    # Where the template draws the gold lines, measured from the top of the book.
    @property
    def foot(self):
        return self.height - 9

    @property
    def label_end(self):
        return self.height - 19

    @property
    def label_height(self):
        return self.height - 38

    @property
    def half_width(self):
        return self.width // 2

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
        return list(zip(self.lines, offsets, strict=False))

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
    def top(self):
        return self.y - SHELF_HEIGHT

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
    font_size = 12 if width < 26 else 14

    room = int((height - 2 * TRIM) / (font_size * LETTER_WIDTH))  # letters per line
    title_space = width - (0 if percent is None else RIBBON_SPACE)
    max_lines = 2 if title_space >= TWO_LINES_FROM else 1
    lines = wrap(title, room, max_lines=max_lines, placeholder="…")

    return Spine(
        book_id=book_id, title=title, lines=lines, font_size=font_size,
        width=width, height=height, colour=number % len(COLOURS),
        binding=BINDINGS[(number // 600) % len(BINDINGS)],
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

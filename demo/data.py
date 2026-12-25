"""What a guest finds in the demo. Change the lists to change the demo."""

# Possible beginnings of the title (the catalogue often has the original
# language) and the author's surname. Oldest read first.
BOOKS = [
    (["The Hobbit"], "Tolkien"),
    (["Harry Potter and the Philosopher", "Harry Potter and the Sorcerer"], "Rowling"),
    (["Coraline"], "Gaiman"),
    (["The Secret Garden"], "Burnett"),
    (["Alice's Adventures in Wonderland"], "Carroll"),
    (["Treasure Island"], "Stevenson"),
    (["Anne of Green Gables"], "Montgomery"),
    (["The Little Prince", "Le petit prince"], "Exup"),
    (["The Hunger Games"], "Collins"),
    (["The Book Thief"], "Zusak"),
    (["Little Women"], "Alcott"),
    (["Pride and Prejudice"], "Austen"),
    (["Jane Eyre"], "Bront"),
    (["Wuthering Heights"], "Bront"),
    (["The Picture of Dorian Gray"], "Wilde"),
    (["Dracula"], "Stoker"),
    (["Animal Farm"], "Orwell"),
    (["Nineteen Eighty-Four", "1984"], "Orwell"),
    (["Brave New World"], "Huxley"),
    (["Fahrenheit 451"], "Bradbury"),
    (["The Great Gatsby"], "Fitzgerald"),
    (["To Kill a Mockingbird"], "Lee"),
    (["Lord of the Flies"], "Golding"),
    (["The Kite Runner"], "Hosseini"),
    (["Life of Pi"], "Martel"),
    (["The Da Vinci Code"], "Brown"),
    (["And Then There Were None"], "Christie"),
    (["The Shining"], "King"),
    (["The Name of the Wind"], "Rothfuss"),
    (["The Song of Achilles"], "Miller"),
    # The next one is being read now, and the diary is about it.
    (["Frankenstein"], "Shelley"),
    # The last ones are on the "want to read" shelf.
    (["Dune"], "Herbert"),
    (["Circe"], "Miller"),
    (["Never Let Me Go"], "Ishiguro"),
    (["Emma"], "Austen"),
]
WANT = 4  # how many at the end of the list are "want to read"

# Page counts and quarter stars (17 is 4.25), used in turn.
PAGES = [310, 223, 162, 331, 200, 292, 320, 96, 374, 552, 449, 279, 500, 416, 254]
RATINGS = [20, 18, 17, 15, 19, 16, 14, 20, 17, 12, 18]

READING_PAGES = 280
READING_NOW_AT = 171

# Newest first: (days ago, pages, thoughts). No gap in the first nine days, so
# the streak is nine days long.
DIARY = [
    (0, 18, "He keeps calling it a monster, but so far it has only been lonely."),
    (1, 24, "The creature tells its own story now. I didn't expect to be on its side."),
    (2, 15, "Read on the tram and missed my stop. Worth it."),
    (3, 21, "He learned to speak by listening through a wall. I had to put the book down for a minute."),
    (4, 12, "Short session before the exam. Still, a page is a page."),
    (5, 26, "Rain, tea and the Alps. The descriptions of the mountains are beautiful."),
    (6, 14, "Victor makes every possible mistake, one after the other."),
    (7, 23, "It's alive, and he runs away. That is the whole tragedy already."),
    (8, 18, "Letters from a ship stuck in the ice. What a way to begin."),
    (12, 30, "Finished the last one tonight. Looking for something darker next."),
    (13, 22, "Two chapters before sleep."),
    (17, 35, "A whole afternoon in the library."),
]

"""Hand-written questions about the story of some books. Each row:

(title, author, difficulty, has_spoilers, question, right answer,
 wrong answer, wrong answer, wrong answer, explanation)
"""

import re
import unicodedata
from functools import cache

from .story_questions import rows as story_rows

SAMPLE_QUESTIONS = [
    # Pride and Prejudice
    ("Pride and Prejudice", "Jane Austen", "easy", False,
     "How many daughters do Mr and Mrs Bennet have?", "Five", "Three", "Four", "Six",
     "Jane, Elizabeth, Mary, Kitty and Lydia."),
    ("Pride and Prejudice", "Jane Austen", "easy", False,
     "Who is the eldest Bennet sister?", "Jane", "Elizabeth", "Lydia", "Mary", ""),
    ("Pride and Prejudice", "Jane Austen", "medium", False,
     "Which friend of Mr Darcy rents Netherfield Park?", "Mr Bingley", "Mr Wickham",
     "Mr Collins", "Colonel Fitzwilliam", ""),
    ("Pride and Prejudice", "Jane Austen", "medium", False,
     "Who is set to inherit the Bennets' home, Longbourn?", "Mr Collins", "Mr Wickham",
     "Mr Bingley", "Mr Darcy",
     "The estate can only pass to a male heir, so it goes to their cousin."),
    ("Pride and Prejudice", "Jane Austen", "hard", False,
     "What is the name of Mr Darcy's estate?", "Pemberley", "Rosings", "Netherfield",
     "Longbourn", "Rosings belongs to his aunt, Lady Catherine de Bourgh."),
    ("Pride and Prejudice", "Jane Austen", "hard", True,
     "Whom does Charlotte Lucas marry?", "Mr Collins", "Mr Bingley", "Mr Wickham",
     "Colonel Fitzwilliam", ""),
    ("Pride and Prejudice", "Jane Austen", "medium", True,
     "Which Bennet sister runs away with Mr Wickham?", "Lydia", "Kitty", "Mary", "Jane", ""),

    # Frankenstein
    ("Frankenstein", "Mary Shelley", "easy", False,
     "What does Victor Frankenstein create?", "A living creature", "A time machine",
     "A flying ship", "A talking clock", ""),
    ("Frankenstein", "Mary Shelley", "medium", False,
     "Who writes the letters that open and close the novel?", "Robert Walton",
     "Henry Clerval", "Elizabeth Lavenza", "Victor's father",
     "Walton is an explorer who meets Victor in the Arctic."),
    ("Frankenstein", "Mary Shelley", "medium", False,
     "At which university does Victor study?", "Ingolstadt", "Oxford", "Geneva", "Paris", ""),
    ("Frankenstein", "Mary Shelley", "hard", False,
     "Who is Victor's closest friend?", "Henry Clerval", "Robert Walton", "William",
     "Ernest", ""),
    ("Frankenstein", "Mary Shelley", "hard", True,
     "Who is wrongly executed for the murder of William?", "Justine Moritz",
     "Elizabeth Lavenza", "Henry Clerval", "Caroline Beaufort", ""),

    # Nineteen Eighty-Four
    ("Nineteen Eighty-Four", "George Orwell", "easy", False,
     "What is the main character's name?", "Winston Smith", "John Smith", "Julia Smith",
     "Emmanuel Goldstein", ""),
    ("Nineteen Eighty-Four", "George Orwell", "easy", False,
     "What is the leader whose face appears on posters everywhere called?", "Big Brother",
     "The Chairman", "Emmanuel Goldstein", "O'Brien", ""),
    ("Nineteen Eighty-Four", "George Orwell", "medium", False,
     "Where does Winston work?", "The Ministry of Truth", "The Ministry of Love",
     "The Ministry of Plenty", "The Ministry of Peace",
     "He rewrites old newspaper articles to match what the Party says now."),
    ("Nineteen Eighty-Four", "George Orwell", "medium", False,
     "What is the language designed to make some thoughts impossible?", "Newspeak",
     "Doublethink", "Oldspeak", "Ingsoc", ""),
    ("Nineteen Eighty-Four", "George Orwell", "hard", False,
     "Which superstate does Winston live in?", "Oceania", "Eurasia", "Eastasia", "Ingsoc", ""),
    ("Nineteen Eighty-Four", "George Orwell", "hard", True,
     "What is waiting for Winston in Room 101?", "Rats", "Spiders", "Snakes", "Fire",
     "Room 101 holds each prisoner's worst fear."),

    # The Hobbit
    ("The Hobbit", "J. R. R. Tolkien", "easy", False,
     "What is the name of the hobbit in the title?", "Bilbo Baggins", "Frodo Baggins",
     "Samwise Gamgee", "Peregrin Took", ""),
    ("The Hobbit", "J. R. R. Tolkien", "easy", False,
     "What is the dragon called?", "Smaug", "Glaurung", "Ancalagon", "Scatha", ""),
    ("The Hobbit", "J. R. R. Tolkien", "medium", False,
     "Which wizard chooses Bilbo for the journey?", "Gandalf", "Saruman", "Radagast",
     "Elrond", ""),
    ("The Hobbit", "J. R. R. Tolkien", "medium", False,
     "How many dwarves go on the journey?", "Thirteen", "Seven", "Nine", "Twelve",
     "They are led by Thorin Oakenshield."),
    ("The Hobbit", "J. R. R. Tolkien", "hard", False,
     "How does Bilbo win his way out of Gollum's cave?", "A riddle contest",
     "A sword fight", "A song", "A game of chess", ""),
    ("The Hobbit", "J. R. R. Tolkien", "hard", True,
     "Who kills Smaug?", "Bard", "Thorin", "Bilbo", "Beorn", ""),

    # Animal Farm
    ("Animal Farm", "George Orwell", "easy", False,
     "Which animals take charge of the farm?", "The pigs", "The horses", "The dogs",
     "The sheep", ""),
    ("Animal Farm", "George Orwell", "medium", False,
     "What is the name of the hard-working cart-horse?", "Boxer", "Clover", "Benjamin",
     "Mollie", ""),
    ("Animal Farm", "George Orwell", "hard", True,
     "Which pig is chased off the farm by the dogs?", "Snowball", "Napoleon", "Squealer",
     "Old Major", ""),

    # Atomic Habits
    ("Atomic Habits", "James Clear", "easy", False,
     "Which of these is one of the book's four laws of behaviour change?", "Make it obvious",
     "Make it perfect", "Make it expensive", "Make it public",
     "The four are: make it obvious, attractive, easy and satisfying."),
    ("Atomic Habits", "James Clear", "easy", False,
     "If you get 1% better every day for a year, how much better do you end up?",
     "About 37 times", "About 4 times", "About 12 times", "About 365 times",
     "1.01 multiplied by itself 365 times is about 37.8."),
    ("Atomic Habits", "James Clear", "medium", False,
     "What does the two-minute rule say?", "A new habit should take less than two minutes to do",
     "Rest for two minutes between tasks", "Plan every day in two minutes",
     "Repeat each habit for two minutes before bed", ""),
    ("Atomic Habits", "James Clear", "medium", False,
     "What is habit stacking?", "Linking a new habit to one you already have",
     "Doing all your habits in the morning", "Doubling a habit every week",
     "Keeping a written list of habits", ""),
    ("Atomic Habits", "James Clear", "medium", False,
     "Which team's tiny improvements does the first chapter describe?", "British Cycling",
     "The New Zealand All Blacks", "The Chicago Bulls", "Manchester United", ""),
    ("Atomic Habits", "James Clear", "hard", False,
     "What does the book call the deepest layer of behaviour change?", "Identity",
     "Outcomes", "Processes", "Rewards", "It means changing what you believe about yourself."),
    ("Atomic Habits", "James Clear", "hard", False,
     "In the four steps of a habit, what comes right after the cue?", "Craving",
     "Response", "Reward", "Repetition", "Cue, craving, response, reward."),

    # Harry Potter and the Philosopher's Stone
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "easy", False,
     "From which platform does the Hogwarts Express leave?", "Nine and three-quarters",
     "Seven and a half", "Ten and a quarter", "Thirteen", ""),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "easy", False,
     "Which house is Harry sorted into?", "Gryffindor", "Slytherin", "Ravenclaw", "Hufflepuff", ""),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "medium", False,
     "What is the name of Harry's owl?", "Hedwig", "Errol", "Scabbers", "Trevor",
     "Scabbers is Ron's rat, and Trevor is Neville's toad."),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "medium", False,
     "What does Hagrid name his baby dragon?", "Norbert", "Fluffy", "Fang", "Aragog",
     "Fluffy is his three-headed dog, and Fang is his boarhound."),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "hard", False,
     "What is the number of the Gringotts vault that Hagrid empties?", "713", "687", "394", "913",
     "Harry's own vault is number 687."),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "hard", True,
     "Who made the Philosopher's Stone?", "Nicolas Flamel", "Albus Dumbledore",
     "Salazar Slytherin", "Godric Gryffindor", ""),
    ("Harry Potter and the Philosopher's Stone", "J. K. Rowling", "medium", True,
     "Which teacher is helping Voldemort?", "Professor Quirrell", "Professor Snape",
     "Professor Flitwick", "Professor McGonagall", ""),

    # A Man Called Ove
    ("A Man Called Ove", "Fredrik Backman", "easy", False,
     "Which make of car does Ove insist on?", "Saab", "Volvo", "BMW", "Audi", ""),
    ("A Man Called Ove", "Fredrik Backman", "easy", False,
     "What was the name of Ove's wife?", "Sonja", "Anita", "Parvaneh", "Lena", ""),
    ("A Man Called Ove", "Fredrik Backman", "easy", False,
     "Which animal ends up living with Ove?", "A cat", "A dog", "A parrot", "A rabbit", ""),
    ("A Man Called Ove", "Fredrik Backman", "medium", False,
     "Which new neighbour slowly becomes Ove's friend?", "Parvaneh", "Anita", "Sonja", "Lena", ""),
    ("A Man Called Ove", "Fredrik Backman", "medium", False,
     "What was the job of Ove's wife?", "Teacher", "Nurse", "Architect", "Baker", ""),
    ("A Man Called Ove", "Fredrik Backman", "medium", False,
     "Which neighbour was Ove's friend before years of quarrelling?", "Rune", "Patrick",
     "Jimmy", "Adrian", "Cars were part of it: Rune drove Volvos."),
    ("A Man Called Ove", "Fredrik Backman", "hard", False,
     "Where does Ove get to know his future wife?", "On a train", "At a dance",
     "In a hospital", "At the seaside", ""),

    # Pet Sematary
    ("Pet Sematary", "Stephen King", "easy", False,
     "What is the surname of the family who move in?", "Creed", "Crandall", "Torrance", "Trenton",
     "The Crandalls are their neighbours."),
    ("Pet Sematary", "Stephen King", "easy", False,
     "What is Louis's job?", "Doctor", "Teacher", "Writer", "Lawyer", ""),
    ("Pet Sematary", "Stephen King", "medium", False,
     "What is the family's cat called?", "Church", "Pascow", "Salem", "Midnight",
     "Short for Winston Churchill."),
    ("Pet Sematary", "Stephen King", "medium", False,
     "Which old neighbour shows Louis the path behind the house?", "Jud Crandall",
     "Victor Pascow", "Steve Masterton", "Irwin Goldman", ""),
    ("Pet Sematary", "Stephen King", "medium", False,
     "In which American state is the story set?", "Maine", "Vermont", "Ohio", "Oregon", ""),
    ("Pet Sematary", "Stephen King", "hard", False,
     "Who appears to Louis in the night to warn him about the burial ground?", "Victor Pascow",
     "Timmy Baterman", "Norma Crandall", "Steve Masterton",
     "He is a student who died on Louis's first day at work."),
    ("Pet Sematary", "Stephen King", "hard", True,
     "Which of the family is killed on the road?", "Gage", "Ellie", "Rachel", "Louis", ""),

    # Where the Crawdads Sing
    ("Where the Crawdads Sing", "Delia Owens", "easy", False,
     "Where does Kya grow up?", "In the marshes of North Carolina", "In the deserts of Arizona",
     "In the mountains of Montana", "By the lakes of Minnesota", ""),
    ("Where the Crawdads Sing", "Delia Owens", "easy", False,
     "What do people in town call Kya?", "The Marsh Girl", "The Shell Girl", "The Bird Girl",
     "The Boat Girl", ""),
    ("Where the Crawdads Sing", "Delia Owens", "medium", False,
     "Who teaches Kya to read?", "Tate", "Chase", "Jodie", "Jumpin'", ""),
    ("Where the Crawdads Sing", "Delia Owens", "medium", False,
     "Whose body is found at the start of the story?", "Chase Andrews", "Tate Walker",
     "Kya's father", "Jumpin'", ""),
    ("Where the Crawdads Sing", "Delia Owens", "medium", False,
     "Who buys mussels from Kya at his small shop on the water?", "Jumpin'", "Tate's father",
     "The sheriff", "Chase", ""),
    ("Where the Crawdads Sing", "Delia Owens", "hard", False,
     "Which object is missing from the dead man?", "A shell necklace", "A silver watch",
     "A gold ring", "A pocket knife", ""),
    ("Where the Crawdads Sing", "Delia Owens", "hard", True,
     "What is Kya's first published book about?", "Seashells", "Mushrooms", "Butterflies",
     "Fish", ""),

    # Twilight
    ("Twilight", "Stephenie Meyer", "easy", False,
     "Which town does Bella move to?", "Forks", "Phoenix", "Port Angeles", "Seattle",
     "She moves there from Phoenix."),
    ("Twilight", "Stephenie Meyer", "easy", False,
     "What is the job of Bella's father?", "Police chief", "Doctor", "Teacher", "Fisherman", ""),
    ("Twilight", "Stephenie Meyer", "medium", False,
     "What does Charlie give Bella when she arrives?", "A red truck", "A motorcycle",
     "A silver Volvo", "A dog", "The silver Volvo is Edward's."),
    ("Twilight", "Stephenie Meyer", "medium", False,
     "Who tells Bella the old legends about the Cullens?", "Jacob Black", "Mike Newton",
     "Jessica Stanley", "Charlie", ""),
    ("Twilight", "Stephenie Meyer", "medium", True,
     "Which of the Cullens can see the future?", "Alice", "Rosalie", "Emmett", "Esme", ""),
    ("Twilight", "Stephenie Meyer", "hard", True,
     "Which game do the Cullens play during a thunderstorm?", "Baseball", "Football",
     "Tennis", "Basketball", "The thunder hides the noise they make."),
    ("Twilight", "Stephenie Meyer", "hard", True,
     "Which vampire hunts Bella?", "James", "Laurent", "Jasper", "Carlisle", ""),

    # The Silent Patient
    ("The Silent Patient", "Alex Michaelides", "easy", False,
     "What is Alicia Berenson's profession?", "Painter", "Actress", "Writer", "Lawyer", ""),
    ("The Silent Patient", "Alex Michaelides", "easy", False,
     "What does Alicia do after her husband's death?", "She stops speaking",
     "She leaves the country", "She changes her name", "She writes to the newspapers", ""),
    ("The Silent Patient", "Alex Michaelides", "medium", False,
     "Who is the psychotherapist determined to treat Alicia?", "Theo Faber",
     "Gabriel Berenson", "Max Berenson", "Jean-Felix Martin", ""),
    ("The Silent Patient", "Alex Michaelides", "medium", False,
     "What is the name of the unit where Alicia is kept?", "The Grove", "The Orchard",
     "Broadmoor", "The Willows", ""),
    ("The Silent Patient", "Alex Michaelides", "medium", False,
     "What was the job of Alicia's husband?", "Fashion photographer", "Architect",
     "Surgeon", "Film director", ""),
    ("The Silent Patient", "Alex Michaelides", "hard", False,
     "What title does Alicia give the painting she makes after the murder?", "Alcestis",
     "Medea", "Antigone", "Electra", ""),
    ("The Silent Patient", "Alex Michaelides", "hard", False,
     "Which Greek playwright wrote the play that the painting is named after?", "Euripides",
     "Sophocles", "Aeschylus", "Aristophanes", ""),
]

# Some books are known under more than one title. Written without accents or
# punctuation, the way plain() leaves them.
ALSO_CALLED = {
    "harry potter and the sorcerers stone": "harry potter and the philosophers stone",
    "en man som heter ove": "a man called ove",
    "1984": "nineteen eighty four",
    "le petit prince": "the little prince",
    "o alquimista": "the alchemist",
    "el alquimista": "the alchemist",
    "percy jackson and the lightning thief": "the lightning thief",
    "percy jackson and the olympians the lightning thief": "the lightning thief",
    "the lightning thief percy jackson and the olympians 1": "the lightning thief",
    "frankenstein or the modern prometheus": "frankenstein",
    "the hobbit or there and back again": "the hobbit",
}


def plain(text):
    """Lowercase, without accents or punctuation: "Brontë's" -> "brontes"."""
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"['\u2019]", "", text)
    return " ".join(re.sub(r"[^a-z0-9]+", " ", text).split())


@cache
def questions_by_book():
    """{plain title: [rows]}, made once. Later rows never repeat an earlier question."""
    books = {}
    for row in [*SAMPLE_QUESTIONS, *story_rows()]:
        books.setdefault(plain(row[0]), []).append(row)
    return books


def samples_for(title, author_names):
    """The hand-written questions for one book: (level, spoilers, question, right,
    [three wrong], explanation). The author's surname must match too."""
    wanted = plain(title)
    wanted = ALSO_CALLED.get(wanted, wanted)
    if wanted not in questions_by_book():
        # "Dracula: a mystery story" -> "dracula"
        wanted = plain(re.split(r"[:;(]", title)[0])
        wanted = ALSO_CALLED.get(wanted, wanted)
    authors = {word for name in author_names for word in plain(name).split()}
    return [
        (level, spoilers, text, right, [wrong_1, wrong_2, wrong_3], explanation)
        for (_, author, level, spoilers, text, right, wrong_1, wrong_2, wrong_3, explanation)
        in questions_by_book().get(wanted, [])
        if plain(author).split()[-1] in authors
    ]

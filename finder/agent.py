"""The book finder: a small AI agent that turns a plot description into titles.

It uses Google's Gemini API, whose free tier needs no credit card.

An "agent" here means the AI works in a loop and can use tools we give it:

1. We send the reader's description and two tools (Gemini calls them
   "function declarations"):
   - search_catalogue: looks a title up in USI's own database.
   - give_suggestions: hands back the final list of 10.
2. The AI thinks of likely books and calls search_catalogue to check which are
   in USI (several at once). We run each search ourselves and send the results
   back. The SDK could run them for us, but we switch that off to stay in control.
3. When it's ready, the AI calls give_suggestions, and the loop ends.

The AI can only read the catalogue, never change it. Its answer is checked
again here: a book id is used only if that book really exists.
"""

from django.conf import settings
from django.db.models import Q

from books.models import Book

# Each turn is one API call. The free tier allows only a few calls a minute,
# so the agent gets 4 turns, and the last one must give the answer.
MAX_TURNS = 4
SUGGESTIONS = 10

SYSTEM = """You help readers of USI, a reading app, find books they half remember.

The reader describes a book or its plot, often vaguely or with mistakes. Suggest
the 10 real, published books that best match, most likely first.

How to work:
1. Think of candidates. Only suggest books you are sure exist, with their real
   authors. Never invent a book.
2. Check your candidates with search_catalogue, which searches USI's catalogue.
   Call it for all your candidates at once, in a single turn.
3. Call give_suggestions with exactly 10 books. For a book found in the
   catalogue, include its book_id. For one that isn't there, leave book_id out;
   it is still worth suggesting.

In "why", say in one short sentence which parts of the description the book
matches. Write it for the reader, in the language they used. Do not give away
endings."""

TOOLS = [
    {
        "name": "search_catalogue",
        "description": (
            "Search USI's catalogue for a book by its title, and optionally its author. "
            "Returns up to 5 matches with their book_id, title, authors and year, or an "
            "empty list if the book isn't in USI."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "title": {"type": "string", "description": "The book's title, or part of it"},
                "author": {"type": "string", "description": "The author's name, if known"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "give_suggestions",
        "description": "Give the reader your final 10 suggestions, best match first.",
        "parameters": {
            "type": "object",
            "properties": {
                "suggestions": {
                    "type": "array",
                    "maxItems": SUGGESTIONS,
                    "items": {
                        "type": "object",
                        "properties": {
                            "title": {"type": "string"},
                            "author": {"type": "string"},
                            "year": {"type": "integer"},
                            "why": {"type": "string"},
                            "book_id": {"type": "integer"},
                        },
                        "required": ["title", "author", "why"],
                    },
                },
            },
            "required": ["suggestions"],
        },
    },
]


class FinderError(Exception):
    """Something went wrong. The message is safe to show readers."""


def available():
    return bool(settings.GEMINI_API_KEY)


# ---------------------------------------------------------------- the tool

def search_catalogue(title, author=""):
    """What search_catalogue returns to the AI: a few matching books, as plain data."""
    title = " ".join(str(title or "").split())[:200]
    author = " ".join(str(author or "").split())[:200]
    if len(title) < 2:
        return []
    books = Book.objects.filter(title__icontains=title)
    if author:
        # The surname alone matches "J. R. R. Tolkien" as well as "Tolkien".
        surname = author.split()[-1]
        books = books.filter(authors__name__icontains=surname)
    books = books.order_by("-popularity", "id").prefetch_related("authors").distinct()[:5]
    return [
        {"book_id": book.pk, "title": book.title, "authors": book.author_names,
         "year": book.first_published}
        for book in books
    ]


# ---------------------------------------------------------------- checking the answer

def short(value, limit):
    return " ".join(str(value or "").split())[:limit]


def matching_book(title, author, book_id):
    """The USI book for a suggestion, or None. Never trusts an id blindly."""
    if isinstance(book_id, int):
        book = Book.objects.filter(pk=book_id).first()
        if book and book.title.casefold() == title.casefold():
            return book
    # No id, or a wrong one: look it up ourselves by exact title and author.
    found = Book.objects.filter(title__iexact=title)
    if author:
        found = found.filter(authors__name__icontains=author.split()[-1])
    return found.order_by("-popularity", "id").first()


def checked(suggestions):
    """Clean up the AI's list: trim text, check ids, drop repeats, keep 10."""
    result, seen = [], set()
    for item in suggestions or []:
        if not isinstance(item, dict):
            continue
        title, author = short(item.get("title"), 300), short(item.get("author"), 200)
        key = (title.casefold(), author.casefold())
        if not title or key in seen:
            continue
        seen.add(key)
        book = matching_book(title, author, item.get("book_id"))
        year = item.get("year")
        result.append({
            "title": book.title if book else title,
            "author": author,
            "year": year if isinstance(year, int) and 0 < year < 3000 else None,
            "why": short(item.get("why"), 400),
            "book_id": book.pk if book else None,
        })
        if len(result) == SUGGESTIONS:
            break
    return result


# ---------------------------------------------------------------- the loop

def make_client():
    from google import genai  # only needed when the feature is used
    from google.genai import types
    return genai.Client(
        api_key=settings.GEMINI_API_KEY,
        http_options=types.HttpOptions(timeout=60_000),  # milliseconds
    )


def config_for(last_turn):
    """The request settings: our tools, and how the AI must use them."""
    from google.genai import types
    return types.GenerateContentConfig(
        system_instruction=SYSTEM,
        tools=[types.Tool(function_declarations=[
            types.FunctionDeclaration(
                name=tool["name"], description=tool["description"],
                parameters_json_schema=tool["parameters"],
            )
            for tool in TOOLS
        ])],
        # ANY: it must call a tool every turn. On the last turn, only give_suggestions.
        tool_config=types.ToolConfig(function_calling_config=types.FunctionCallingConfig(
            mode="ANY",
            allowed_function_names=["give_suggestions"] if last_turn else None,
        )),
        # We run the tools ourselves; don't let the SDK do it.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        max_output_tokens=4000,
    )


def friendly(error):
    """A message for readers. 429 means the free tier's per-minute limit was hit."""
    if getattr(error, "code", None) == 429:
        return "The finder is busy right now. Please try again in a minute."
    return "The finder couldn't reach the AI just now. Please try again later."


def find_books(description, client=None):
    """Run the agent. Returns (suggestions, usage) where usage counts tokens and lookups."""
    from google.genai import types

    client = client or make_client()
    contents = [types.Content(role="user", parts=[
        types.Part.from_text(text=f"<description>\n{description}\n</description>"),
    ])]
    usage = {"input_tokens": 0, "output_tokens": 0, "lookups": 0}

    for turn in range(MAX_TURNS):
        try:
            response = client.models.generate_content(
                model=settings.FINDER_MODEL,
                contents=contents,
                config=config_for(last_turn=turn == MAX_TURNS - 1),
            )
        except Exception as error:  # network, key, rate limit...
            raise FinderError(friendly(error)) from error

        meta = response.usage_metadata
        usage["input_tokens"] += getattr(meta, "prompt_token_count", 0) or 0
        usage["output_tokens"] += getattr(meta, "candidates_token_count", 0) or 0

        calls = response.function_calls or []
        if not calls:
            raise FinderError("The finder got confused. Please try describing the book again.")
        # Keep the AI's own turn in the conversation, so it remembers what it asked.
        contents.append(response.candidates[0].content)

        answers = []
        for call in calls:
            args = dict(call.args or {})
            if call.name == "give_suggestions":
                return checked(args.get("suggestions")), usage
            if call.name == "search_catalogue":
                usage["lookups"] += 1
                found = search_catalogue(args.get("title"), args.get("author"))
                answers.append(types.Part.from_function_response(
                    name=call.name, id=call.id, response={"books": found},
                ))
        if not answers:
            raise FinderError("The finder got confused. Please try describing the book again.")
        contents.append(types.Content(role="user", parts=answers))

    raise FinderError("The finder took too long. Please try again.")

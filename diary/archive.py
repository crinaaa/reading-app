"""The diary archive: pick a year, then a month, then a day.

Only the chosen day's entries are loaded, so the page stays quick even with
thousands of entries. Counting per year, month and day is done by the database
with GROUP BY.
"""

from calendar import Calendar, month_name
from datetime import date

from django.db.models import Count
from django.db.models.functions import ExtractDay, ExtractMonth, ExtractYear


def number_from(request, name):
    """A whole number from the address, or None if it is missing or odd."""
    try:
        return int(request.GET.get(name, ""))
    except ValueError:
        return None


def counts(entries, part):
    """{year, month or day: number of entries}. part is ExtractYear and so on."""
    return dict(
        entries.annotate(part=part("date")).values("part")
        .annotate(total=Count("id")).values_list("part", "total")
    )


def browse(user, request):
    entries = user.diary
    years = counts(entries, ExtractYear)
    if not years:
        return {"years": []}

    # Anything missing or odd in the address falls back to the newest.
    year = number_from(request, "year")
    if year not in years:
        year = max(years)
    in_year = entries.filter(date__year=year)
    months = counts(in_year, ExtractMonth)

    month = number_from(request, "month")
    if month not in months:
        month = max(months)
    in_month = in_year.filter(date__month=month)
    days = counts(in_month, ExtractDay)

    day = number_from(request, "day")
    if day not in days:
        day = None

    return {
        "years": [{"number": y, "count": years[y]} for y in sorted(years, reverse=True)],
        "year": year,
        "months": [
            {"number": m, "name": month_name[m][:3], "count": months.get(m, 0)}
            for m in range(1, 13)
        ],
        "month": month,
        "month_name": month_name[month],
        # monthdayscalendar gives weeks from Monday, with 0 for days outside the month.
        "weeks": [
            [{"number": d, "count": days.get(d, 0)} for d in week]
            for week in Calendar().monthdayscalendar(year, month)
        ],
        "day": day,
        "chosen_date": date(year, month, day) if day else None,
        "chosen": (
            in_month.filter(date__day=day).select_related("book")
            .defer("book__description", "book__subjects").order_by("id")
            if day else []
        ),
    }

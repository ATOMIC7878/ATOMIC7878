"""Pure calculations over fetched data. No network, no drawing, easy to test."""
from __future__ import annotations

from datetime import date, datetime, timedelta, timezone


def tz(offset_minutes: int):
    return timezone(timedelta(minutes=offset_minutes))


def parse_days(raw) -> list[tuple[date, int]]:
    return sorted((date.fromisoformat(d), int(n)) for d, n in (raw or []))


def window_total(days, end: date, length: int) -> int:
    start = end - timedelta(days=length - 1)
    return sum(n for d, n in days if start <= d <= end)


def streaks(days, today: date) -> tuple[int, int]:
    """(current, longest). A quiet *today* does not break the streak until the day is over."""
    longest = run = 0
    previous = None
    for d, n in days:
        if d > today:
            break
        if n > 0:
            run = run + 1 if previous == d - timedelta(days=1) and run else 1
            previous = d
            longest = max(longest, run)
        else:
            run = 0
    counts = dict(days)
    cursor = today if counts.get(today, 0) > 0 else today - timedelta(days=1)
    current = 0
    while counts.get(cursor, 0) > 0:
        current += 1
        cursor -= timedelta(days=1)
    return current, longest


def change(current: int, previous: int):
    """Percentage change, or None when there is no meaningful baseline."""
    if previous <= 0:
        return None
    return (current - previous) / previous * 100


def weeks(days) -> list[dict]:
    """Group days into GitHub's Sunday-first calendar weeks."""
    out: dict[date, dict] = {}
    for d, n in days:
        start = d - timedelta(days=(d.weekday() + 1) % 7)
        week = out.setdefault(start, {"start": start, "count": 0, "days": 0})
        week["count"] += n
        week["days"] += 1
    return [out[k] for k in sorted(out)]


def summary(contributions, as_of: date) -> dict | None:
    if not contributions or not contributions.get("days"):
        return None
    days = [(d, n) for d, n in parse_days(contributions["days"]) if d <= as_of]
    if not days:
        return None
    current, longest = streaks(days, as_of)
    last30 = window_total(days, as_of, 30)
    prev30 = window_total(days, as_of - timedelta(days=30), 30)
    return {
        "as_of": as_of,
        "first_day": days[0][0],
        "last30": last30,
        "previous30": prev30,
        "change": change(last30, prev30),
        "year": sum(n for _, n in days),
        "current_streak": current,
        "longest_streak": longest,
        "weeks": weeks(days),
    }


def as_of_date(contributions, offset_minutes: int) -> date | None:
    """The day the contribution data describes, taken from when it was fetched."""
    if not contributions or not contributions.get("fetched_at"):
        return None
    stamp = datetime.fromisoformat(contributions["fetched_at"]).astimezone(tz(offset_minutes)).date()
    days = parse_days(contributions.get("days"))
    # GitHub's calendar can lag the local date by a day; never report days it has not sent.
    return min(stamp, days[-1][0]) if days else stamp


def language_shares(repos: dict, excluded_repos, excluded_by_repo, max_rows: int = 8) -> dict:
    totals: dict[str, int] = {}
    counted, from_archive, unavailable = [], [], []
    for full_name, repo in sorted(repos.items()):
        short = full_name.split("/")[-1]
        if repo.get("fork") or repo.get("archived") or full_name in excluded_repos or short in excluded_repos:
            continue
        if full_name.lower() == f"{full_name.split('/')[0]}/{full_name.split('/')[0]}".lower():
            continue
        skip = set(excluded_by_repo.get(short, []))
        langs = {k: v for k, v in (repo.get("languages") or {}).items() if k not in skip and v > 0}
        if not langs:
            unavailable.append(short)
            continue
        counted.append(short)
        if repo.get("languages_source") == "archive":
            from_archive.append(short)
        for name, size in langs.items():
            totals[name] = totals.get(name, 0) + size
    grand = sum(totals.values())
    ordered = sorted(totals.items(), key=lambda kv: (-kv[1], kv[0]))
    if len(ordered) > max_rows:
        head, tail = ordered[: max_rows - 1], ordered[max_rows - 1:]
        ordered = head + [("Other", sum(v for _, v in tail))]
    rows = [{"name": n, "bytes": v, "percent": v / grand * 100} for n, v in ordered] if grand else []
    return {"rows": rows, "total": grand, "repositories": counted, "from_archive": from_archive,
            "unavailable": unavailable}


def percent_label(value: float) -> str:
    if value <= 0:
        return "0%"
    if value < 0.1:
        return "<0.1%"
    return f"{value:.1f}%"

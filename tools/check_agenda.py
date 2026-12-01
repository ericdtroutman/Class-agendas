#!/usr/bin/env python3
"""Check both agenda pages for easy-to-miss mistakes. It only reads; it never changes a file.

  python3 tools/check_agenda.py

Run from the repo root, after adding a week and before committing.

Problems (these show up wrong on the page, so fix them first):
  * a day's unit isn't in the page's `units` list (its heading turns plain grey)
  * a date that isn't a real date, falls on a weekend, or is entered twice
  * a day with no title
  * a Canvas link that isn't "assignments/NUMBER", or a website link that doesn't start with http
  * an `updated` date that isn't a real date

Heads-ups (worth a look, but nothing is broken):
  * a class day in the last 2 weeks, or coming up, with no "If you missed it" line
  * a class day with nothing under "did"
  * days typed out of date order (the page still sorts them, but they're harder to find when editing)
  * "Last updated" is older than the last saved change to that page
"""
import json, re, subprocess, sys
from datetime import date, timedelta
from pathlib import Path

PAGES = ["astro-ocean/index.html", "earth-space/index.html"]
RECENT_DAYS = 14  # how far back the "If you missed it" check looks


def js_to_json(src):
    """Turn the AGENDA DATA block (a JavaScript object) into JSON, without touching text inside quotes."""
    out, i, n = [], 0, len(src)
    while i < n:
        c = src[i]
        if c == '"':                                  # copy a whole "..." string as is
            j = i + 1
            while src[j] != '"':
                j += 2 if src[j] == "\\" else 1
            out.append(src[i:j + 1]); i = j + 1
        elif src.startswith("//", i):                 # drop // comments
            while i < n and src[i] != "\n":
                i += 1
        elif c.isalpha() or c == "_":                 # a bare word: a key (quote it) or true/false/null
            j = i
            while j < n and (src[j].isalnum() or src[j] == "_"):
                j += 1
            word = src[i:j]
            out.append(word if word in ("true", "false", "null") else f'"{word}"'); i = j
        else:
            out.append(c); i += 1
    return re.sub(r",(\s*[\]}])", r"\1", "".join(out))  # drop trailing commas


def load(page):
    s = Path(page).read_text()
    m = re.search(r"window\.CLASS\s*=\s*(\{.*?\n\});", s, re.S)
    if not m:
        raise ValueError("couldn't find the AGENDA DATA block (window.CLASS = { ... };)")
    return json.loads(js_to_json(m.group(1)))


def where_broken(page):
    """When the page won't read, try each day on its own to say which one has the typo."""
    s = Path(page).read_text()
    for m in re.finditer(r'\n  (\{ date: "([^"]*)".*?)(?=\n  \{ date: |\n  \]|\n  //)', s, re.S):
        block = m.group(1).rstrip().rstrip(",")
        try:
            json.loads(js_to_json(block))
        except (json.JSONDecodeError, IndexError):
            return f"The typo is in the {m.group(2)} day: look for a missing comma, quote or bracket."
        if not re.search(r"\}\s*,\s*$", m.group(1)) and re.match(r"\s*\n  \{ date:", s[m.end():]):
            return f"The {m.group(2)} day is missing the comma after its closing }}."
    return None


def last_saved(page):
    """The date of the page's last change: today if it has unsaved edits, else its last commit."""
    try:
        if subprocess.run(["git", "diff", "--quiet", "HEAD", "--", page]).returncode:
            return date.today()
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", page], capture_output=True, text=True).stdout.strip()
        return date.fromisoformat(out) if out else None
    except (OSError, ValueError):
        return None


def real_date(s):
    try:
        return date.fromisoformat(s) if re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or "") else None
    except ValueError:
        return None


def check(page, today):
    problems, headsups = [], []
    try:
        C = load(page)
    except (ValueError, json.JSONDecodeError) as e:
        return [f"The page couldn't be read, so nothing else was checked. {where_broken(page) or e}"], []

    units = C.get("units", [])
    seen, prev = {}, None
    for e in C.get("days", []):
        raw = e.get("date", "")
        d = real_date(raw)
        label = f'{raw} "{e.get("title", "(no title)")}"'
        if not d:
            problems.append(f'{label}: "{raw}" isn\'t a real date. Write it like 2026-12-07.')
            continue
        if d.weekday() >= 5:
            problems.append(f"{label}: {d.month}/{d.day} is a {d:%A}.")
        if raw in seen:
            problems.append(f'{label}: {d.month}/{d.day} is entered twice (also "{seen[raw]}").')
        seen[raw] = e.get("title", "")
        if prev and d < prev:
            headsups.append(f"{label}: typed after {prev.month}/{prev.day}, so the days are out of order in the file.")
        prev = max(prev, d) if prev else d
        if not e.get("title"):
            problems.append(f"{label}: has no title.")
        if e.get("unit") not in units:
            problems.append(f'{label}: unit "{e.get("unit")}" isn\'t in the units list at the top of the page, '
                            f"so its heading shows plain grey. Add it to the list, or fix the spelling to match one of: {', '.join(units)}.")
        for m in e.get("mats", []):
            if "canvas" in m and not re.fullmatch(r"assignments/\d+", m["canvas"]):
                problems.append(f'{label}: the Canvas link for "{m.get("name")}" should look like assignments/123456, not "{m["canvas"]}".')
            if "url" in m and not re.match(r"https?://", m["url"]):
                problems.append(f'{label}: the website link for "{m.get("name")}" should start with https://.')
        if not e.get("off"):
            if not e.get("did"):
                headsups.append(f'{label}: nothing under "did" (what we did in class).')
            if not e.get("missed") and d >= today - timedelta(days=RECENT_DAYS):
                headsups.append(f'{label}: no "If you missed it" line.')

    upd = real_date(C.get("updated"))
    if not upd:
        problems.append(f'"updated" at the top of the page is "{C.get("updated")}", which isn\'t a real date. Write it like 2026-12-07.')
    else:
        saved = last_saved(page)
        if saved and upd < saved:
            headsups.append(f'"Last updated" says {upd:%b %-d} but the page was last changed {saved:%b %-d}. Set updated: "{saved.isoformat()}".')
    return problems, headsups


def main():
    today = date.today()
    total = 0
    for page in PAGES:
        problems, headsups = check(page, today)
        total += len(problems)
        print(f"== {page}")
        if not problems and not headsups:
            print("  All good.")
        for p in problems:
            print("  PROBLEM:  " + p)
        for h in headsups:
            print("  heads-up: " + h)
        print()
    print("Nothing to fix." if total == 0 else f"{total} problem(s) to fix before publishing.")
    sys.exit(1 if total else 0)


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""ESS date map: Arianna's plan date -> Eric's teaching date (one school day later).

This file is the single source of truth for the ESS shift. Never work the shift out by hand.

  python3 tools/ess_dates.py 2026-11-02 2026-11-13     # Eric's days in that range, with her day for each

Change OVERRIDES when Eric keeps a day in place or moves one; change SWAPS when he teaches
something else on purpose (the agenda/slide then follow his plan, not hers).
"""
import sys
from datetime import date, timedelta

FIRST, LAST = date(2026, 9, 2), date(2027, 6, 25)

# Ken-Ton 2026-27 no-school days (inclusive ranges) and Regents weeks (no regular class).
NO_SCHOOL = [("2026-09-04", "2026-09-04"), ("2026-09-07", "2026-09-07"), ("2026-10-12", "2026-10-12"),
             ("2026-11-03", "2026-11-03"), ("2026-11-11", "2026-11-11"), ("2026-11-25", "2026-11-27"),
             ("2026-12-24", "2027-01-01"), ("2027-01-18", "2027-01-18"), ("2027-02-15", "2027-02-19"),
             ("2027-03-12", "2027-03-12"), ("2027-03-26", "2027-04-02"), ("2027-05-31", "2027-05-31"),
             ("2027-06-18", "2027-06-18")]
REGENTS = [("2027-01-25", "2027-01-29"), ("2027-06-14", "2027-06-25")]

# her date -> his date, where Eric changed the normal shift (Eric, 10/27-10/28).
OVERRIDES = {
    "2026-10-29": "2026-11-02",  # her Cluster/Test Review moved to his Monday
    "2026-10-30": "2026-10-30",  # Halloween Carbon Cycle Activity stays on 10/30
    # Eric, 12/17: The Martian started 12/17, so 12/17-12/23 run on her own dates
    # (her 12/22 PTO sheet lands on 12/22, when Eric is out too), and her 12/16
    # (Same Place, Two Telescopes + start the Light and Spectra Learning Guide) moves to 1/4.
    # Normal one-day shift resumes 1/5 (her 1/4 = his 1/5).
    "2026-12-16": "2027-01-04",
    "2026-12-17": "2026-12-17",
    "2026-12-18": "2026-12-18",
    "2026-12-21": "2026-12-21",
    "2026-12-22": "2026-12-22",
    "2026-12-23": "2026-12-23",
}

# his date -> what he did instead of her lesson (on purpose).
SWAPS = {
    "2026-10-26": "Rock Odyssey (film) in place of her In Class Lab 3 (crayon rock cycle)",
    "2026-11-18": "Farther Than the Moon only; Eric is not doing her Artemis II Video Log (Eric, 11/18)",
    "2026-11-20": "Anchor Chart 3 pages 4-5 (Seasons and Motion in the Sky) moved up from 11/30; Unearthing Mars moved to 11/30-12/1 for supplies (Eric, 11/20)",
    "2026-11-23": "Quarterly Review only (no Lab Letter), then start Design a Buffalo House with the interactive; Mars finish moved to 12/1 (Eric, 11/20)",
    "2026-11-24": "Finish Design a Buffalo House, no Artemis Video Log (Eric, 11/20)",
    "2026-11-30": "Electives Expo, no ESS class (same day as hers, not shifted); her 11/24 Buffalo House + Anchor Chart were done 11/20-11/24 (Eric, 11/20)",
    "2026-12-01": "Unearthing Mars Investigation day 1 (moved from 11/20 for supplies); her row here is the Expo (Eric, 11/20)",
    "2026-12-02": "Finish Unearthing Mars (due 12/3), then her 12/1 (Shortest Day review + start LG3); normal one-day shift resumes 12/3 (Eric, 11/20)",
    "2026-12-11": "Paper SOLVE, Formation and Early History interactive review, then her sub-day sheet The Rock That Hit a Car in New York; Make the Moon Lab moved to 12/14 (Eric, 12/11)",
    "2026-12-14": "Make the Moon Lab (her 12/10, moved from 12/11); her 12/11 row (LG review, Anchor Chart, Mastery Check) moves to her Mon 12/14 = Eric's Tue 12/15, so the normal one-day shift continues from 12/15 once she re-plans (Eric, 12/11); Eric cut that row on 12/15 (no LG review, Anchor Chart pages 8-9 or Formation Mastery Check) so the class stays on her shifted plan: Cluster Practice 12/15, Unit 3 Test 12/16 (Eric, 12/15)",
    "2026-12-17": "Started The Martian with the viewing guide (her 12/17), a day early; her 12/16 Two Telescopes + Learning Guide moved to 1/4 (Eric, 12/17)",
    "2027-01-04": "Her 12/16 (Same Place, Two Telescopes + start Learning Guide: Light, Spectra), moved past break; her 12/23 Martian day is already done (Eric, 12/17)",
}


def _expand(ranges):
    out = set()
    for a, b in ranges:
        d, e = date.fromisoformat(a), date.fromisoformat(b)
        while d <= e:
            out.add(d)
            d += timedelta(days=1)
    return out


OFF = _expand(NO_SCHOOL)
REG = _expand(REGENTS)


def is_class_day(d):
    return FIRST <= d <= LAST and d.weekday() < 5 and d not in OFF and d not in REG


def next_class_day(d):
    d += timedelta(days=1)
    while not is_class_day(d):
        d += timedelta(days=1)
        if d > LAST:
            return None
    return d


def his_date(her):
    """Her plan date (date or 'YYYY-MM-DD') -> Eric's date."""
    her = her if isinstance(her, date) else date.fromisoformat(her)
    if her.isoformat() in OVERRIDES:
        return date.fromisoformat(OVERRIDES[her.isoformat()])
    return next_class_day(her)


def her_date(his):
    """Eric's date -> her plan date (None if no plan day maps there)."""
    his = his if isinstance(his, date) else date.fromisoformat(his)
    d = his - timedelta(days=30)  # wide enough for a day moved past break
    while d <= his:
        if is_class_day(d) and his_date(d) == his:
            return d
        d += timedelta(days=1)
    return None


def off_reason(d):
    if d in OFF:
        return "no school"
    if d in REG:
        return "Regents"
    if d.weekday() >= 5:
        return "weekend"
    return None


def md(d):
    return f"{d.month}/{d.day}"


if __name__ == "__main__":
    a = date.fromisoformat(sys.argv[1]) if len(sys.argv) > 1 else date.today()
    b = date.fromisoformat(sys.argv[2]) if len(sys.argv) > 2 else a + timedelta(days=6)
    d = a
    print("Eric's day      | her plan day | note")
    while d <= b:
        if d.weekday() < 5:
            r = off_reason(d)
            if r:
                print(f"{d:%a} {md(d):<10} | {'-':<12} | {r}")
            else:
                h = her_date(d)
                note = SWAPS.get(d.isoformat(), "")
                if h and h.isoformat() in OVERRIDES:
                    note = (note + " " if note else "") + "(override)"
                print(f"{d:%a} {md(d):<10} | {(f'{h:%a} ' + md(h)) if h else 'none':<12} | {note}")
        d += timedelta(days=1)

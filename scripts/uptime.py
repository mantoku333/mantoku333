from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import re

def uptime(today):
    # Calendar anniversaries, including leap years and missed daily runs.
    # Anchor the public uptime counter at 21 years, 11 months in Dec 2026.
    months = 21 * 12 + 11 + (today.year - 2026) * 12 + today.month - 12
    months -= today.day < 22
    year, month = divmod(today.year * 12 + today.month - 1 - (today.day < 22), 12)
    days = (today - date(year, month + 1, 22)).days
    years, months = divmod(months, 12)
    return ", ".join(f"{n} {unit}" + ("s" if n != 1 else "")
                     for n, unit in [(years, "year"), (months, "month"), (days, "day")])

def render(template, today):
    svg, count = re.subn(r'(<text [^>]*class="uptime"[^>]*>)[^<]*',
                         lambda m: m[1] + uptime(today), template)
    if count != 2:
        raise ValueError("Expected both monochrome and color uptime labels")
    return svg

if __name__ == "__main__":
    today = datetime.now(ZoneInfo("Asia/Tokyo")).date()
    svg = render(Path("assets/header.svg").read_text(encoding="utf8"), today)
    Path("header.svg").write_text(svg, encoding="utf8")

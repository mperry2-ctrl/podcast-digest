"""Read the public podcast feeds and choose the episodes for one digest."""
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from zoneinfo import ZoneInfo

from common import CONFIG


def get(url, timeout=60):
    return urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=timeout)


def window(date=None, now=None):
    """The 24 hours up to the latest daily run time, or up to that time on the given date."""
    zone = ZoneInfo(CONFIG["timezone"])
    now = now or datetime.now(zone)
    if date:
        end = datetime.fromisoformat(date).replace(hour=CONFIG["run_hour"], tzinfo=zone)
    else:
        end = now.astimezone(zone).replace(hour=CONFIG["run_hour"], minute=0, second=0, microsecond=0)
        if end > now:
            end -= timedelta(days=1)
    return end - timedelta(days=1), end


def read_feed(key):
    show = CONFIG["shows"][key]
    found = {}
    for item in ET.fromstring(get(show["feed"]).read()).findall("./channel/item"):
        audio, date = item.find("enclosure"), item.findtext("pubDate")
        if audio is None or not date:
            continue
        published = parsedate_to_datetime(date)
        if published.tzinfo is None:  # feeds that write "-0000" mean UTC
            published = published.replace(tzinfo=timezone.utc)
        base = name = f"{key}-{published:%Y-%m-%d}"
        n = 2
        while name in found:
            name, n = f"{base}-{n}", n + 1
        found[name] = {"show": show["name"], "color": show["color"], "title": (item.findtext("title") or "").strip(),
                       "published": published.isoformat(), "audio": audio.get("url")}
    return found


def new_episodes(start, end):
    """Return ({name: episode}, [problem])."""
    episodes, problems = {}, []
    with ThreadPoolExecutor(4) as pool:
        jobs = {key: pool.submit(read_feed, key) for key in CONFIG["shows"]}
    for key, job in jobs.items():
        if job.exception():
            problems.append(f"Could not read the feed for {CONFIG['shows'][key]['name']}: {job.exception()}")
            continue
        episodes |= {n: e for n, e in job.result().items() if start < datetime.fromisoformat(e["published"]) <= end}
    return episodes, problems

"""Make the digest in three steps. DAILY.md says how Claude runs them.

python run.py prepare [--date YYYY-MM-DD]   find, download and transcribe; prints MORE until finished, then READY or NONE
python run.py next                          check answers and list the reading jobs left; prints DONE when finished
python run.py finish                        build data/digest.html, and email it if email is on
"""
import argparse
import json
import time

import digest
import feeds
import jobs
from common import DATA, read, write
from send_email import send
from transcribe import download, transcribe

BUDGET = 420  # seconds of work per "prepare" call, so each one ends within Claude's 10-minute command limit


def failed(run, name, why):
    e = run["episodes"].pop(name)
    print(f"{name}: FAILED {why}")
    run["problems"].append(f"Could not process {e['show']}: {e['title']}")


def prepare(date):
    deadline = time.time() + BUDGET
    start, end = feeds.window(date)
    key = end.isoformat()
    state = DATA / "run" / "current.json"
    run = read("run", "current") if state.exists() else {}
    if run.get("window") != key:
        episodes, problems = feeds.new_episodes(start, end)
        run = {"window": key, "episodes": episodes, "problems": problems}
        write("run", "current", run)
        try:
            text = feeds.get("https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqtraded.txt").read().decode()
            if text.startswith("Nasdaq Traded|") and text.count("\n") > 5000:
                (DATA / "symbols.txt").write_text(text)
        except OSError as error:
            print(f"Using the saved stock list ({error})")
        print(f"{len(episodes)} new episodes: {', '.join(episodes) or 'none'}", *problems, sep="\n")
    for name, e in list(run["episodes"].items()):
        try:
            if not transcribe(name, download(name, e["audio"]), deadline):
                write("run", "current", run)
                return print("MORE")
        except Exception as error:  # one bad episode must not stop the others
            failed(run, name, error)
    write("run", "current", run)
    print("READY" if run["episodes"] or run["problems"] else "NONE")


def next_jobs():
    run, todo = read("run", "current"), []
    for name in list(run["episodes"]):
        more, error = jobs.advance(name)
        if error:
            failed(run, name, error)
        todo += more
    write("run", "current", run)
    print(json.dumps(todo, indent=1) if todo else "DONE")


def finish():
    run = read("run", "current")
    for name in run["episodes"]:
        if jobs.advance(name) != ([], None):
            raise SystemExit(f"{name} is not finished. Run: python run.py next")
    if not run["episodes"]:
        raise SystemExit("Nothing to show.\n" + "\n".join(run["problems"]))
    text = digest.build(run["episodes"], run["problems"])
    print(text, f"\n\nPage: {DATA / 'digest.html'}")
    count = len(run["episodes"])
    try:
        print(send(f"Podcast digest: {count} new episode{'s' * (count != 1)}", text, (DATA / "digest.html").read_text()))
    except Exception as error:  # the digest itself is still good
        print(f"EMAIL FAILED: {error}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("step", choices=["prepare", "next", "finish"])
    parser.add_argument("--date")
    args = parser.parse_args()
    {"prepare": lambda: prepare(args.date), "next": next_jobs, "finish": finish}[args.step]()

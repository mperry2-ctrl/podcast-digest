"""The reading jobs Claude does for each episode, and the checks on every answer."""
import json
import re

from common import DATA, ROOT, clock, read, write

TRIES = 3
KINDS = ("ads", "summaries", "stocks", "matches")
TEXT, NUM = str, int
SHAPES = {
    "ads": ("sections", {"kind": ("paid_ad", "self_promo", "break_marker", "sign_off"), "advertiser": TEXT,
                         "first_line": NUM, "last_line": NUM, "confidence": ("high", "medium", "low"), "evidence": TEXT}),
    "summaries": ("bullets", {"lead": TEXT, "text": TEXT, "lines": list}),
    "stocks": ("mentions", {
        "company": TEXT, "heard_as": TEXT, "ticker": TEXT, "horizon": TEXT, "reason": TEXT, "quote": TEXT, "note": TEXT,
        "listing": ("us_listed", "foreign_only", "private", "index_or_fund", "unknown"),
        "role": ("pick", "award", "discussed", "passing"), "call": ("buy", "sell", "both", "none"),
        "tone": ("good", "bad", "mixed", "mention"), "stance": ("positive", "negative", "mixed", "neutral"),
        "quote_line": NUM, "disclosure": bool}),
    "matches": ("matches", {"id": NUM, "ticker": TEXT}),
}
GENERIC = set("the inc corp corporation company co group holdings holding plc ltd class common stock ordinary shares "
              "and of a b c new american depositary trust sa nv etf fund".split())


def words(text):
    return {w for w in re.findall(r"[a-z0-9]+", text.lower().replace("'s", "")) if w not in GENERIC}


def same_name(company, listed):
    a, b = words(company), words(listed)
    initials = "".join(w[0] for w in re.findall(r"[a-z]+", listed.lower()) if w not in GENERIC)
    return bool(a & b) or any(len(w) >= 3 and initials.startswith(w) for w in a)


def load_symbols():
    rows = (line.split("|") for line in symbols_file().read_text().splitlines()[1:])
    return {r[1]: r[2] for r in rows if len(r) > 7 and r[7] != "Y"}  # r[7] marks test symbols


def symbols_file():
    """Today's official list if it could be downloaded, else the copy that ships with the project."""
    fresh = DATA / "symbols.txt"
    return fresh if fresh.exists() else ROOT / "symbols.txt"


def check_shape(kind, answer):
    key, fields = SHAPES[kind]
    if not isinstance(answer, dict) or not isinstance(answer.get(key), list):
        raise ValueError(f'the file must be an object with a list called "{key}"')
    for row in answer[key]:
        for field, want in fields.items():
            value = row.get(field) if isinstance(row, dict) else None
            good = value in want if isinstance(want, tuple) else type(value) is want
            if not good:
                raise ValueError(f"bad or missing '{field}' in {json.dumps(row)[:200]}")
    if kind == "summaries" and not (isinstance(answer.get("gist"), str) and answer["gist"].strip()):
        raise ValueError("gist is missing")


def ad_lines(name, *kinds):
    return {i for a in read("ads", name)["sections"] if not kinds or a["kind"] in kinds
            for i in range(a["first_line"], a["last_line"] + 1)}


def accept_ads(name, answer, segments):
    last = -1
    answer["sections"].sort(key=lambda s: s["first_line"])
    for s in answer["sections"]:
        if not last < s["first_line"] <= s["last_line"] < len(segments):
            raise ValueError(f"bad or overlapping section: {s}")
        last = s["last_line"]


def accept_summaries(name, answer, segments):
    skip = ad_lines(name)
    if not 1 <= len(answer["bullets"]) <= 3:
        raise ValueError("there must be 1 to 3 bullets")
    for b in answer["bullets"]:
        if not b["lines"] or any(type(i) is not int or i in skip or not 0 <= i < len(segments) for i in b["lines"]):
            raise ValueError(f"bullet cites a line that is not in the input: {b}")
        b["start"] = segments[min(b["lines"])]["start"]


def accept_stocks(name, answer, segments):
    for m in answer["mentions"]:
        m["ticker"] = m["ticker"].strip().upper().lstrip("$")
        if m["call"] != "none" and not m["reason"].strip():
            raise ValueError(f"a buy or sell call needs a reason: {m['company']}")


def accept_matches(name, answer, segments):
    ask = json.loads((DATA / "input" / f"{name}.matches.txt").read_text())
    for r in answer["matches"]:
        if str(r["id"]) not in ask or (r["ticker"] and r["ticker"] not in ask[str(r["id"])]["choices"]):
            raise ValueError(f"not one of the choices: {r}")


ACCEPT = {"ads": accept_ads, "summaries": accept_summaries, "stocks": accept_stocks, "matches": accept_matches}


def doubtful(name):
    """Companies whose ticker is missing, unlisted or listed under another name, with possible matches."""
    funds = re.compile(r"\b(etf|etn|fund|trust|daily|2x|proshares|warrants?|units?|rights?|preferred)\b", re.I)
    symbols, ask = load_symbols(), {}
    for i, m in enumerate(read("stocks", name)["mentions"]):
        if m["listing"] not in ("us_listed", "unknown") or (
                m["ticker"] in symbols and same_name(m["company"], symbols[m["ticker"]])):
            continue
        want = words(m["company"] + " " + m["heard_as"])
        near = {t: n for t, n in symbols.items() if want & words(n) and not funds.search(n)}
        first = {m["ticker"]: symbols[m["ticker"]]} if m["ticker"] in symbols else {}
        if first | near:
            ask[i] = {"company": m["company"], "heard_as": m["heard_as"], "quote": m["quote"], "note": m["note"],
                      "choices": dict(list((first | near).items())[:40])}
    return ask


def make_input(kind, name, segments):
    """The text a reader sees for this job, or None if there is nothing to ask."""
    if kind == "matches":
        ask = doubtful(name)
        return json.dumps(ask, indent=1) if ask else None
    if kind == "ads":
        ends = [0.0] + [s["end"] for s in segments]
        return "\n".join(f"[{s['id']} | {clock(s['start'])} | {max(0, s['start'] - ends[s['id']]):.1f}s] {s['text']}"
                         for s in segments)
    skip = ad_lines(name) if kind == "summaries" else ad_lines(name, "paid_ad", "break_marker")
    return "\n".join(f"[{s['id']}] {s['text']}" for s in segments if s["id"] not in skip)


def advance(name):
    """Check any new answers for one episode. Return (jobs still to do, error if the episode has failed)."""
    segments = read("transcripts", name)["segments"]
    todo = []
    for kind in KINDS:
        done = lambda k: (DATA / k / f"{name}.json").exists()
        needs = {"ads": [], "summaries": ["ads"], "stocks": ["ads"], "matches": ["stocks"]}[kind]
        if done(kind) or not all(map(done, needs)):
            continue
        source, answer = DATA / "input" / f"{name}.{kind}.txt", DATA / "answers" / f"{name}.{kind}.json"
        tries = DATA / "tries" / f"{name}.{kind}.json"
        errors = json.loads(tries.read_text()) if tries.exists() else []
        if not source.exists():
            text = make_input(kind, name, segments)
            if text is None:
                write(kind, name, {"matches": []})
                continue
            source.parent.mkdir(parents=True, exist_ok=True)
            source.write_text(text)
        if answer.exists():
            try:
                value = json.loads(answer.read_text())
                check_shape(kind, value)
                ACCEPT[kind](name, value, segments)
                write(kind, name, value)
                answer.unlink()
                more, failed = advance(name)  # this answer may unlock later jobs
                return more, failed
            except ValueError as error:  # includes broken JSON
                answer.unlink()
                errors.append(str(error)[:400])
                write("tries", f"{name}.{kind}", errors)
        if len(errors) >= TRIES:
            return [], f"{kind}: {errors[-1]}"
        answer.parent.mkdir(parents=True, exist_ok=True)
        todo.append({"instructions": str(ROOT / "prompts" / f"{kind}.md"), "input": str(source), "output": str(answer),
                     **({"fix_from_last_try": errors[-1]} if errors else {})})
    return todo, None


def final_mentions(name):
    """Mentions with the second-look tickers applied. A ticker that is not on the official list is dropped."""
    mentions, symbols = read("stocks", name)["mentions"], load_symbols()
    for r in read("matches", name)["matches"]:
        mentions[r["id"]]["ticker"] = r["ticker"]
    for m in mentions:
        if m["ticker"] not in symbols:
            m["ticker"] = ""
    return mentions

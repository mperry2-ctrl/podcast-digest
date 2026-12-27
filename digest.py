"""Build the digest page. Writes data/digest.html and data/digest.txt."""
from datetime import datetime
from html import escape
from zoneinfo import ZoneInfo

from common import CONFIG, DATA, clock, read
from jobs import final_mentions

CALLS = {"buy": ("BUY", "#15803d"), "sell": ("SELL", "#b91c1c"), "both": ("SPLIT", "#a16207")}
TONES = [("good", "Good", "#166534", "#dcfce7"), ("bad", "Bad", "#991b1b", "#fee2e2"),
         ("mixed", "Mixed", "#854d0e", "#fef3c7")]
CHIPS = 6  # most stocks shown per tone
NOTE = ("Buy and Sell: a speaker would buy or sell it, picked it, or predicted it will do well or badly. Good, Bad and "
        "Mixed: the tone of what was said. AI-written from automatic transcripts. Not financial advice.")
FONT = "font-family:-apple-system,'Segoe UI',Helvetica,Arial,sans-serif"


def stocks(name):
    """Calls, and companies by tone. Passing mentions stay in data/stocks but out of the digest."""
    calls, tones = [], {k: [] for k, *_ in TONES}
    for m in final_mentions(name):
        if m["call"] != "none":
            calls.append(m)
        elif m["listing"] not in ("index_or_fund", "private") and m["role"] != "passing" and m["tone"] in tones:
            tones[m["tone"]].append(m)
    return calls, tones


def ticker_of(m):
    return "" if m["ticker"].lower() == m["company"].lower() else m["ticker"]


def label(m):
    return f"{m['company']} {ticker_of(m)}".strip()


def chip(m, ink, fill):
    ticker = f' <span style="font-weight:400">{escape(ticker_of(m))}</span>' if ticker_of(m) else ""
    return (f'<span style="display:inline-block;background:{fill};color:{ink};border-radius:5px;padding:2px 8px;'
            f'margin:0 4px 5px 0;font-size:13px;line-height:19px;font-weight:600">{escape(m["company"])}{ticker}</span>')


def episode_block(name, e):
    s, (calls, tones) = read("summaries", name), stocks(name)
    color = e["color"]
    h = [f'<tr><td style="padding:0 0 14px"><table role="presentation" width="100%" cellpadding="0" cellspacing="0" '
         f'style="background:#ffffff;border-top:5px solid {color};border-radius:8px"><tr><td style="padding:16px 20px 14px">'
         f'<div style="color:{color};font-size:14px;font-weight:700">{escape(e["show"])}</div>'
         f'<div style="color:#0f172a;font-size:20px;line-height:26px;font-weight:700;margin:2px 0 10px">{escape(s["gist"])}</div>']
    t = [f"\n{e['show'].upper()}\n{s['gist']}"]
    for b in s["bullets"]:
        h.append(f'<div style="font-size:15px;line-height:22px;color:#334155;margin:0 0 8px"><b style="color:#0f172a">'
                 f'{escape(b["lead"])}:</b> {escape(b["text"])} '
                 f'<span style="color:#64748b;font-size:12px">{clock(b["start"])}</span></div>')
        t.append(f"  - {b['lead']}: {b['text']} [{clock(b['start'])}]")
    if calls:
        h.append('<table role="presentation" cellpadding="0" cellspacing="0" style="margin:10px 0 4px">')
        for m in calls:
            word, fill = CALLS[m["call"]]
            h.append(f'<tr><td valign="top" style="padding:0 10px 6px 0"><span style="display:inline-block;background:{fill};'
                     f'color:#ffffff;border-radius:5px;padding:2px 8px;font-size:12px;line-height:18px;font-weight:700">{word}</span></td>'
                     f'<td style="font-size:14px;line-height:21px;color:#334155;padding:0 0 6px"><b style="color:#0f172a">'
                     f'{escape(label(m))}</b> {escape(m["reason"])}</td></tr>')
            t.append(f"  {word} {label(m)}: {m['reason']}")
        h.append("</table>")
    rows = [(k, word, ink, fill) for k, word, ink, fill in TONES if tones[k]]
    if rows:
        h.append('<table role="presentation" cellpadding="0" cellspacing="0" style="margin-top:8px">')
        for k, word, ink, fill in rows:
            more = len(tones[k]) - CHIPS
            extra = f'<span style="color:#64748b;font-size:13px">+{more} more</span>' if more > 0 else ""
            h.append(f'<tr><td valign="top" style="color:{ink};font-size:13px;line-height:23px;font-weight:700;padding-right:10px">'
                     f'{word}</td><td>{"".join(chip(m, ink, fill) for m in tones[k][:CHIPS])}{extra}</td></tr>')
            t.append(f"  {word}: {', '.join(map(label, tones[k][:CHIPS]))}" + (f" +{more} more" if more > 0 else ""))
        h.append("</table>")
    h.append("</td></tr></table></td></tr>")
    return "".join(h), "\n".join(t)


def build(episodes, problems=()):
    names = sorted(episodes, key=lambda n: episodes[n]["published"])

    def day(n):
        d = datetime.fromisoformat(episodes[n]["published"]).astimezone(ZoneInfo(CONFIG["timezone"]))
        return f"{d:%A, %B} {d.day}"

    days = list(dict.fromkeys(map(day, names)))
    span = days[0] + (f" to {days[-1]}" if len(days) > 1 else "")
    count = f"{len(names)} new episode{'s' * (len(names) != 1)}"
    blocks = [episode_block(n, episodes[n]) for n in names]
    alerts = "".join(f'<tr><td style="padding:0 0 14px;color:#991b1b;font-size:14px">{escape(p)}</td></tr>' for p in problems)
    html = (f'<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,'
            f'initial-scale=1"><title>Podcast digest</title></head><body style="margin:0;background:#e8edf4">'
            f'<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="background:#e8edf4;{FONT}"><tr>'
            f'<td align="center" style="padding:20px 10px"><table role="presentation" width="100%" cellpadding="0" '
            f'cellspacing="0" style="max-width:600px;text-align:left"><tr><td style="background:#0f172a;border-radius:8px;'
            f'padding:18px 20px"><div style="color:#ffffff;font-size:24px;line-height:30px;font-weight:700">Podcast digest</div>'
            f'<div style="color:#cbd5e1;font-size:14px;line-height:20px">{span} &nbsp; {count}</div></td></tr>'
            f'<tr><td style="height:14px"></td></tr>{alerts}{"".join(b[0] for b in blocks)}'
            f'<tr><td style="color:#475569;font-size:12px;line-height:18px;padding:0 6px">{NOTE}</td></tr>'
            f'</table></td></tr></table></body></html>')
    text = "\n".join([f"PODCAST DIGEST\n{span}, {count}", *(f"! {p}" for p in problems), *(b[1] for b in blocks), "\n" + NOTE])
    (DATA / "digest.html").write_text(html)
    (DATA / "digest.txt").write_text(text)
    return text


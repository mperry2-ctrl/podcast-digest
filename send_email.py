"""Optional email. Settings are under "email" in config.json, or EMAIL_METHOD and DIGEST_TO in the environment; keys never go in this project's files.

method "none":   no email.
method "resend": sends over the web through resend.com, which works in Claude's cloud. The key is a network secret for
                 api.resend.com, which Claude's cloud adds to the request, or RESEND_API_KEY on your own computer.
method "gmail":  sends from your own computer. Needs GMAIL_ADDRESS and GMAIL_APP_PASSWORD in the environment.
"""
import json
import os
import smtplib
import urllib.request
from email.message import EmailMessage

from common import CONFIG


def send(subject, text, html):
    """Return a line saying what happened."""
    settings = CONFIG["email"]
    to = os.environ.get("DIGEST_TO") or settings["to"]
    method = os.environ.get("EMAIL_METHOD") or settings["method"]
    if method == "none":
        return "Email is off"
    if not to:
        raise ValueError("no address: set DIGEST_TO in the environment, or email.to in config.json")
    if method == "resend":
        headers = {"Content-Type": "application/json", "User-Agent": "podcast-digest"}
        if os.environ.get("RESEND_API_KEY"):
            headers["Authorization"] = "Bearer " + os.environ["RESEND_API_KEY"]
        body = {"from": settings["from"], "to": [to], "subject": subject, "text": text, "html": html}
        request = urllib.request.Request("https://api.resend.com/emails", json.dumps(body).encode(), headers)
        urllib.request.urlopen(request, timeout=30).close()
    elif method == "gmail":
        message = EmailMessage()
        message["Subject"], message["From"], message["To"] = subject, os.environ["GMAIL_ADDRESS"], to
        message.set_content(text)
        message.add_alternative(html, subtype="html")
        with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as server:
            server.login(os.environ["GMAIL_ADDRESS"], "".join(os.environ["GMAIL_APP_PASSWORD"].split()))
            server.send_message(message)
    else:
        raise ValueError(f"unknown email method {method!r}")
    return "Email sent"

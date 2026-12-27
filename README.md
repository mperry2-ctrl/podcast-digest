# Podcast digest

A short daily page of what business podcasts said about stocks: the main points of each episode, any buy or sell calls, and
whether each company was talked about well or badly.

**To set it up,** paste this into Claude:

> Read https://raw.githubusercontent.com/mperry2-ctrl/podcast-digest/main/SETUP.md and help me set it up, one step at a time.

It runs as a scheduled task in Claude's cloud. Nothing is installed on your computer.

How it works: `run.py prepare` reads the public podcast feeds and transcribes new episodes with Whisper, a free speech-to-text model.
Claude agents that can only read and write files then mark the ads, sum up each episode and list the companies. `run.py`
checks every answer and compares tickers with the official US stock list. `DAILY.md` has the full steps, and `config.json` the settings.

Tests: `python -m unittest discover tests`

The digest is AI-written from automatic transcripts, so names and views can be wrong. It is not financial advice.

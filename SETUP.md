# Setup guide

For Claude: you are helping someone set this up for themselves. Give them **one step at a time**, in plain words, and
wait for them to say it worked before moving on. They do not need to write code or install anything. If a screen looks
different from this guide, ask what they see. Never ask them to paste a password or key into the chat.

What they will have: every morning their own Claude listens to four business podcasts and makes a short, colourful page of
what was said about stocks. It runs in Claude's cloud, so their computer can be off.

They need: a paid Claude plan (Pro is enough), a free GitHub account, and a web browser. A computer is easier than a phone.
There is nothing else to pay for, but each run uses part of their Claude plan's normal limits.

## Step 1. Connect GitHub
Open https://claude.ai/code and sign in. If it asks to connect GitHub, follow the prompts. They can create a free account
at https://github.com/signup first. Claude only needs to read this public project, so they do not have to give it access
to any private projects.

## Step 2. Start a new scheduled task
Open https://claude.ai/code/routines and create a new task.
- Name: `Podcast digest`
- Repository: `mperry2-ctrl/podcast-digest`
- Prompt: `Read DAILY.md in this repository and follow it exactly.`
- Schedule: every day at 7:07 a.m. (The digest covers the 24 hours up to 7 a.m. Central time.)
- Connectors: remove all of them. This job does not need any.

## Step 3. Give it a cloud environment
In the task's environment picker, add a new environment called `Podcast digest`.

Network access: `Limited`, with "Allow package managers" left on. Paste these under Allowed domains:

```
*.megaphone.fm
*.acast.com
*.podtrac.com
pdst.fm
pscrb.fm
*.pscrb.fm
mgln.ai
pdrl.fm
*.swap.fm
www.nasdaqtrader.com
huggingface.co
*.huggingface.co
*.hf.co
```

Setup script:

```
pip install --break-system-packages faster-whisper==1.2.1 ctranslate2==4.9.5 miniaudio==1.73 || true
python3 -c "from faster_whisper import download_model; download_model('small.en')" || true
```

Leave environment variables empty. Save the environment, then save the task.

## Step 4. Try it
Press **Run now** and open the run to watch. It can take up to about an hour. It should finish with a link to the digest.
On a day with no new episodes it says so. If it reports a blocked site, add that site to Allowed domains and run it again.

## Optional: also get it by email
The digest is always in the run on claude.ai/code, so this can wait.
1. Create a free account at https://resend.com **using the address the digest should go to**. Its free test sender only
   delivers to the account's own address. Create an API key there.
2. In the `Podcast digest` environment, add a **network secret**: type Bearer, the key as its value, and `api.resend.com` as the allowed
   website. Claude never sees the key.
3. In the same environment, add these environment variables: `DIGEST_TO=their@address.com` and `EMAIL_METHOD=resend`.

## Changing things later
The shows, colours, time zone and hour are in `config.json`. To change them, they need their own copy: press **Fork** on this project's GitHub
page, edit the file there, and choose the fork as the task's repository. A fork also means that later changes
to this project only reach them if they choose to update.

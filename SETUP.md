# Setup guide

For Claude: you are helping someone set this up for themselves. Give them **one step at a time**, in plain words, and
wait for them to say it worked before moving on. They do not need to write code or install anything. If a screen looks
different from this guide, ask what they see and help them find the nearest match. Never ask them to paste a password or
key into the chat. When a step has a block to paste, show the whole block so they can copy it from the chat.

Keep a running list of anything that went wrong, was confusing or did not match this guide: the step, what they saw, and what
fixed it. If they ask for a summary of the issues, give them that list in a form they can copy.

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
Test on a day that is sure to have episodes, because weekends and holidays may have none:
1. Open https://claude.ai/code and start a new session with the repository `mperry2-ctrl/podcast-digest` and the `Podcast digest`
   environment.
2. Send: `Read DAILY.md in this repository and follow it exactly, but make the digest for 2026-12-18.`

It can take up to about an hour, and they can close the page while it works. It should finish with a link to the digest,
covering four episodes. After that the scheduled task does the same thing every morning by itself. On a day with no new
episodes it just says so.

## If something goes wrong
- **The project is not in the repository list:** GitHub is not connected yet, so go back to Step 1. If the list only shows their
  own projects, try pasting `https://github.com/mperry2-ctrl/podcast-digest`. If that fails too, press **Fork** on the project's
  GitHub page and choose the fork.
- **A site is blocked (403 or a name-lookup error):** add that site to Allowed domains, save, and start a new session.
- **Whisper is missing or will not install:** check that the setup script was pasted in full and that "Allow package managers" is on.
- **It stops part-way:** reply `Carry on from where you stopped, following DAILY.md.` Finished work is kept within a session.
- **No page appears:** the text of the digest should be in the final reply. Ask Claude there to publish `data/digest.html`.
- **Anything else:** copy the error into this chat.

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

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

## Step 1. Get their own copy
They get their own copy of the project, so they can change anything later just by asking Claude.
1. Sign in at https://github.com, or create a free account at https://github.com/signup.
2. Open https://github.com/mperry2-ctrl/podcast-digest/fork and press **Create fork**.

Ask for their GitHub username. Their copy is `USERNAME/podcast-digest`: use that name in every step below. It is public, so it must never hold
private details. (If they are `mperry2-ctrl`, they already own the original: skip the fork and use it directly.)

## Step 2. Connect GitHub to Claude
Open https://claude.ai/code and sign in. If it asks to connect GitHub, follow the prompts. When GitHub asks which projects Claude may
use, they can choose only `podcast-digest`. Claude needs that to save changes to their copy.

## Step 3. Create the daily task
For Claude: go through these one at a time, in this order, which matches the form from top to bottom. Give the exact text to paste
for each one, with their real GitHub username filled in.

**3a. Open the form.** Go to https://claude.ai/code/routines, click **New**, then click **Set up manually**.

**3b. Name.** Paste:

```
Podcast digest
```

**3c. Instructions.** Paste this. It never needs to change:

```
Read DAILY.md in this repository and follow it exactly.
```

**3d. Trigger.** Choose a schedule: every day at **7:07 AM**. (Each digest covers the 24 hours up to 7 a.m. Central time.)

**3e. Repository.** Choose their own copy:

```
USERNAME/podcast-digest
```

**3f. Cloud environment.** Open the environment picker and add a new one. In the window that opens, fill in:

1. **Name:** `Podcast digest`
2. **Network access:** choose **Full**. (For Claude: explain the choice in a sentence or two, and recommend Full.)
   - **Full (recommended):** the job can open any website, so adding podcasts later just works. The downside is that if something ever
     tricked or broke the job, nothing would limit which sites it could contact. The risk is low here: the only account it can reach
     is GitHub, for the projects they allowed in Step 2, it cannot see their computer or email, and the helpers that read the podcasts can only read and write files.
   - **Limited:** the job can only reach sites on a list. It is safer, but a new podcast may not work until its sites are added. If they
     prefer this, use the list under "Limited network access" near the end of this guide.
3. **Environment variables:** leave empty.
4. **Setup script:** paste both lines:

```
pip install --break-system-packages faster-whisper==1.2.1 ctranslate2==4.9.5 miniaudio==1.73 || true
python3 -c "from faster_whisper import download_model; download_model('small.en')" || true
```

Save it, and check that the task now shows `Podcast digest` as its environment, not `Default`.

**3g. Connectors.** If any are listed, remove them all. This job does not need them.

**3h. Create.** Click the button that creates the task. `Podcast digest` should now be in the list, set to run daily.

## Step 4. Try it
Test on a day that is sure to have episodes, because weekends and holidays may have none:
1. Open https://claude.ai/code and start a new session with the repository `USERNAME/podcast-digest` and the `Podcast digest`
   environment.
2. Send: `Read DAILY.md in this repository and follow it exactly, but make the digest for 2026-12-18.`

It can take up to about an hour, and they can close the page while it works. It should finish with a link to the digest,
covering four episodes. After that the scheduled task does the same thing every morning by itself. On a day with no new
episodes it just says so.

## If something goes wrong
- **The project is not in the repository list:** GitHub is not connected, or Claude was not given access to the copy. Go back to Step 2.
- **A site is blocked (403 or a name-lookup error):** switch the environment to Full network access, or add
  that site to Allowed domains. Save, and start a new session.
- **Whisper is missing or will not install:** check that the setup script was pasted in full. With Limited access, also check that
  "Allow package managers" is ticked.
- **It stops part-way:** reply `Carry on from where you stopped, following DAILY.md.` Finished work is kept within a session.
- **No page appears:** the text of the digest should be in the final reply. Ask Claude there to publish `data/digest.html`.
- **Anything else:** copy the error into this chat.

## Limited network access
Only for people who chose Limited in step 3f. Leave **Allow package managers** ticked, and paste this under **Allowed domains**:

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

## Optional: also get it by email
The digest is always in the run on claude.ai/code, so this can wait.
1. Create a free account at https://resend.com **using the address the digest should go to**. Its free test sender only
   delivers to the account's own address. Create an API key there.
2. In the `Podcast digest` environment, add a **network secret**: type Bearer, the key as its value, and `api.resend.com` as the allowed
   website. Claude never sees the key.
3. In the same environment, add these environment variables: `DIGEST_TO=their@address.com` and `EMAIL_METHOD=resend`.

## Changing things later
The scheduled task stays as it is. It always reads the latest version of their copy, so they change the copy:
1. Open https://claude.ai/code and start a session with `USERNAME/podcast-digest` and the `Podcast digest` environment.
2. Say what they want in plain words, such as "add another podcast", "make the bullets shorter" or "use a dark background".

Claude makes the change, can show a sample, and saves it to their copy when they are happy. If it opens a pull request instead, they press
**Merge** on GitHub. The next morning's run uses it. A different run time also needs a new schedule on the task itself.

Changes to the original project do not reach their copy unless they press **Sync fork** on its GitHub page.

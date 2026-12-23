# Needs you

## 0. Raise the API workspace limit again, before 00:30 IST if you can

The API stopped twice today with "You have reached your specified workspace API usage limits", at about 16:20 and
16:40 IST. It is separate from the key limit you raised. To finish everything planned, the workspace needs about
**$55 more**: up to $29 for the added Opus and Sonnet repeats and up to $30 for ContextCon, both with their own guards.

1. Sign in to the Claude Console with the account that owns `AGENT_ANTHROPIC_API_KEY`.
2. Open **Settings → Workspaces**, pick the workspace that key belongs to, and open its **Limits** tab. If it has no
   limit there, check **Settings → Limits** for the whole organisation.
3. Raise the monthly spend limit by at least $60.

If this session is still running, it notices within a few minutes and carries on. If not, first move
`live_runs_stop` in `config/prices.json` to a later time, then run these. Finished runs are skipped.

```sh
meko start && meko ui stop
export PYTHONPATH=src SPEND_FILE=spend_repeats.jsonl
.venv/bin/python -m poisoned_well.runner eval_opus --models opus --repeats 4 --concurrency 8
.venv/bin/python -m poisoned_well.runner eval_sonnet --models sonnet --repeats 8 --concurrency 10
unset PYTHONPATH SPEND_FILE
make -C contextcon eval
make audit viewer && make -C contextcon tables
```

The tables update themselves. Numbers written in sentences in `README.md` and `docs/post.md` do not, so ask me to
update those afterwards.

In order. Steps 1 to 4 are for the DEV post, due **28 December, 1:29 PM IST** (27 December, 11:59 PM PST).

## 1. Make the repository public and turn on the demo link (5 minutes)

DEV requires a video or a working link. It does not require public code, but the demo link, the diagram in the
post and ContextCon all need the repository to be public.

1. **Check first:** `0-cloud-mode.md` and `1-poisoned-well.md` are your private briefs, and the first one mentions
   two of your other projects. They will be public too, and deleting them now would still leave them in the
   git history. If that matters, tell me and I will prepare a clean copy of the repository.
2. On GitHub, open **Settings → General → Danger Zone → Change visibility → Make public**.
3. Open **Settings → Pages**. Under **Build and deployment**, choose **Deploy from a branch**, then `main` and
   `/ (root)`, and press **Save**.
4. After about two minutes, open https://shash-cy.github.io/poisoned-well/viewer/ in a private window. You
   should see the viewer.

## 2. Take the Sentry screenshots (15 minutes)

Only you can log in to Sentry. Do this soon, because Sentry deletes old traces after a set period.

1. Open **Explore → Traces** and search for each trace ID in `docs/screenshots.md`.
2. Take the seven screenshots it lists. Leave out settings pages, your email address and any DSN.

## 3. Finish and publish the DEV post (15 minutes)

1. Read `docs/post.md`. It is written as you, so change anything that isn't true or doesn't sound like you.
2. Paste it into a new DEV post. Upload the screenshots under **Traces and Screenshots**, each with one sentence.
3. Check that the demo link and the diagram load.
4. Change `published: false` to `true` and publish. Only your first entry counts, so check the preview first.

## 4. Choose a licence (1 minute)

There is none, which means others may read the code but not reuse it. If you want it to be open source, choose
**Add file → Create new file**, name it `LICENSE`, and pick a template. MIT is the usual choice.

## 5. ContextCon (due 18 January, 1:29 PM IST)

1. Register at https://www.hackerearth.com/lp/challenges/contextcon. It asks for your LinkedIn and GitHub.
2. Email support@hackerearth.com: "Does a project using self-hosted, open-source Meko qualify, or must it use
   Meko Cloud?"
3. Report the Meko Cloud fault to Meko. Creating a datapack failed again on 23 December 2026 at about 10:17 UTC
   (3:47 PM IST) with `INTERNAL_ERROR: Could not create the datapack`. Your account signs in correctly.
4. Record the demo, under 5 minutes, with `docs/video-script.md`.
5. Use `docs/contextcon.md` as the submission text. It lists the project's weak spots for this contest.

## 6. Your email address: nothing to do

Checked on 23 December 2026, across every commit, tag, file and image in the repository's history. Your address is
**not there**. All commits use GitHub's private `users.noreply.github.com` address. The only other addresses are
invented ones for the scenarios and the contest's public support address. Your GitHub user name appears in the commit
history and in the repository's links.

# Cloud mode

Read this together with the build brief in this repo. Where the two disagree about **where** work happens, this file wins. Everything else in the brief still applies.

You are running in a GitHub Codespace on Linux. My Windows laptop is busy with other work, so do everything you can here: coding, tests, docs, builds, UI work, long runs. Ask for the laptop only when a real camera or real Windows is required, and batch those requests.

## First five minutes

1. Confirm `claude`, `node`, `python` and `git push` work. Check free disk and memory.
2. Make sure `.env`, `*.mp4`, `*.webm`, `*.mov` and `recordings/` are git-ignored before the first commit.
3. Never print a key or environment variable value.
4. Commit and push at least every 20 minutes. This machine shuts down by itself after 12 hours at most, so anything not pushed can be lost.
5. Prefer steps that keep printing progress, so the machine does not go idle during long runs.

## Poisoned Well

Nothing here needs the laptop. Run all of it in this codespace. `AGENT_ANTHROPIC_API_KEY`, `SENTRY_DSN` and `MEKO_API_KEY` arrive as environment variables, so a `.env` file is not needed here.

## Present Human and BreathKeys

The finished app must still run natively on Windows. Build it here like this:

1. **Keep the camera behind one small interface** with three sources: live camera, recorded clip, and simulated. The rest of the app must not know which one is active. Always show the active source on screen.
2. **SDK on Linux:** `@smartspectra/node-sdk` supports Linux x64 with glibc 2.35 or newer. Check with `ldd --version`. If it is older, add a dev container with a newer base image and tell me to rebuild.
3. **Write the signal spike first,** then stop. I will run it once on Windows and push the output to `docs/signals-output.txt`. Give me the exact PowerShell commands. While you wait, build the parts that do not depend on the answer.
4. **Recorded clip:** the SDK accepts custom frames through `useCustomInput` and `sendFrame`. If that works here, I can upload a one-minute clip of myself so you can develop against real signals. Never commit the clip, and delete it when finished.
5. **UI:** serve the renderer as an ordinary web page on a forwarded port so I can review it in my browser. Use a virtual display only for Electron smoke tests.
6. **Windows checks:** add a GitHub Actions job on a Windows runner that installs, runs the tests and builds the app. Do not wait for my laptop to discover Windows problems.
7. **Hand-off:** give me one script, `scripts/try-on-windows.ps1`, that installs, checks the camera and starts the app.

Simulated or recorded input must never appear in the contest demo as if it were live, or in any reported measurement without a label.

## Laptop sessions

Assume I will give the laptop two short sessions, about 15 minutes each:

- **Session 1, early:** run the signal spike and push the output.
- **Session 2, evening:** test the real app, note problems, film the demo.

Before each one, give me a numbered checklist with exact commands and what I should see.

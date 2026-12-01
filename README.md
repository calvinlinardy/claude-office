# Claude Office

A pixel-art office for your [Claude Code](https://claude.com/claude-code) sessions. Every active session is a worker: they type at their desk while busy, hang out in the break room when idle, leave reports on your desk when they finish, and knock on your door when they need your approval. You walk around as the boss and talk to them.

> Unofficial fan project. Not affiliated with or endorsed by Anthropic.

## What it does

- **Live roster.** Sessions on this Mac are read from `claude agents --json` every 3 seconds. Closed sessions walk out; background sessions and sessions with no real conversation are hidden.
- **Rooms.** CEO office (you), Executive Suite (sessions on this Mac), Break Room (idle workers), Annex (sessions on your other machines).
- **Moods, by urgency.**
  | | Meaning | What the worker does |
  |---|---|---|
  | 🔴 Needs approval | waiting on a permission prompt | waits at your door, phones you, leaves a note, raises a hand |
  | 🟠 Has a question | Claude's last reply asks you something | leaves a note, waits at their desk |
  | 🔵 Report ready | Claude finished | drops a report on your desk, takes a break |
  | 🟢 Working | busy | types at their desk |
  | ✓ Signed off | you signed the report | naps in the break room |
- **Talk to workers.** Walk up and press **E** (or click them) to read the conversation and reply. Replies are typed into the session's iTerm2 tab for you.
- **Sign off reports** to mark a session as done; a new reply un-signs it.
- **Day and night** follow your local time, with lamps, screens and the aquarium glowing at night.

## Requirements

- macOS with [iTerm2](https://iterm2.com) (replies and "Open terminal" use iTerm2 AppleScript)
- Node.js 18+ (no npm packages needed)
- Python 3 + Pillow (`pip3 install pillow`) for the one-time asset setup
- Claude Code installed at `~/.local/bin/claude` (or set `CLAUDE_BIN`)
- The **Cozy Office & Workplace** pixel-art pack by Coppercrumb Studio (paid, see below)

## Setup

```bash
git clone https://github.com/calvinlinardy/claude-office.git
cd claude-office
python3 tools/setup_assets.py ~/Downloads/coppercrumb_cozy_office_workplace_v1.0.zip
npm start            # or: node server.js
```

Open <http://127.0.0.1:4777>.

### Controls

| Key | Action |
|---|---|
| W A S D / arrows | walk |
| E / Space | talk, read your desk, answer the phone, sit, feed the fish |
| Click a worker | open their panel |
| Esc | leave the reply box, then close the panel |

## Sessions on other machines

There is no public API that lists Remote Control sessions across devices, so the Annex has two sources:

1. **Receptionist (works today).** Open a Claude Code session with Remote Control on and ask it to run `ListAgents`, then pipe the Remote Control rows into `python3 update_remote.py`. This costs a Claude turn each time you refresh.
2. **Hooks (no token cost).** Point Claude Code hooks on the other machine at `POST /api/signal` with the header `X-Office-Key: <data/signal_key.txt>`. The server also listens on the Mac's [Tailscale](https://tailscale.com) address (signals only, no UI), so this works when the machines are on different networks. Once signals arrive they replace the receptionist list.

## Privacy and security

- The office UI only binds to `127.0.0.1`, checks the `Host` header, and needs a random per-run token, so other websites can't call it.
- The Tailscale listener only accepts `/api/signal` with the secret key.
- Everything about your sessions stays in `data/` (git-ignored).

## Art licence

The pixel art is **not** in this repo. The Coppercrumb licence allows using it in your own projects but not sharing the loose files, so each user installs their own purchased copy with `tools/setup_assets.py`. That script also builds the custom CEO suite, the boss character and the night window variants from the pack.

## Licence

Code: [MIT](LICENSE).

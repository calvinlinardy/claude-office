<div align="center">

# Claude Office

**A pixel-art office for your Claude Code sessions.**
Every active session is a worker. Walk around as the boss, see who's busy, who's done and who needs you, and talk to them.

![License: MIT](https://img.shields.io/badge/license-MIT-f2b84b?style=flat-square)
![Platform: macOS](https://img.shields.io/badge/platform-macOS-1f1d26?style=flat-square&logo=apple)
![Node 18+](https://img.shields.io/badge/node-18%2B-6fd39a?style=flat-square&logo=node.js&logoColor=white)
![No dependencies](https://img.shields.io/badge/dependencies-0-93a6cc?style=flat-square)

<img src="docs/screenshots/office-day.png" alt="The office during the day: CEO office, Executive Suite, Break Room and Annex with workers" width="100%">

<sub>Unofficial fan project. Not affiliated with or endorsed by Anthropic.</sub>

</div>

---

## Why

When you run several Claude Code sessions across machines, it's easy to lose track of which one finished, which one is waiting on a question, and which one is stuck on a permission prompt. Claude Office turns that into something you can see at a glance: an office where your sessions are people.

## Features

<table>
<tr>
<td width="50%" valign="top">

### 🧑‍💼 Sessions become workers
Each active Claude Code session gets a desk and a name tag. Working sessions type at their desk; idle ones grab coffee, play ping-pong or nap in the break room. Closed sessions walk out.

### 🚦 Urgency you can see
| | Meaning |
|---|---|
| 🔴 | **Needs approval:** stuck on a permission prompt |
| 🟠 | **Has a question:** Claude's reply asks you something |
| 🔵 | **Report ready:** finished, waiting for review |
| 🟢 | **Working** |
| ✓ | **Signed off:** you marked it done |

</td>
<td width="50%" valign="top">

### 🚪 Workers come to you
A worker who needs approval waits at your door, phones your desk, leaves a note or raises a hand, then takes a break if you're busy. Finished work lands on your desk as a report you can **sign off**.

### 💬 Talk without leaving the office
Walk up and press **E** to read the conversation. Replies are typed straight into the session's iTerm2 tab.

### 🌙 Day and night
The windows follow your local time. At night the lamps, screens and aquarium glow.

</td>
</tr>
</table>

<div align="center">
<img src="docs/screenshots/needs-approval.png" alt="A worker waiting at the CEO's door asking 'Boss, got a sec?'" width="49%">
<img src="docs/screenshots/office-night.png" alt="The office at night with glowing lamps and screens" width="49%">
</div>

### The worker panel

Click a worker (or press **E** next to them) to see the session, the latest conversation with tool calls folded away, and a reply box. You can keep walking around with the panel open.

<img src="docs/screenshots/worker-panel.png" alt="Worker panel showing a conversation about release notes, with a reply box and Sign off button" width="100%">

## Quick start

```bash
git clone https://github.com/calvinlinardy/claude-office.git
cd claude-office
python3 tools/setup_assets.py ~/Downloads/coppercrumb_cozy_office_workplace_v1.0.zip   # see "Art" below
npm start
```

Then open **<http://127.0.0.1:4777>**. Add `?demo` to the URL to see the office with made-up sessions.

### Requirements

| | |
|---|---|
| **macOS** with [iTerm2](https://iterm2.com) | replies and "Open terminal" use iTerm2 AppleScript |
| **Node.js 18+** | no npm packages needed |
| **Python 3** + Pillow | one-time asset setup (`pip3 install pillow`) |
| **Claude Code** | expected at `~/.local/bin/claude`, or set `CLAUDE_BIN` |
| **Cozy Office & Workplace** pixel-art pack | by Coppercrumb Studio, paid (see below) |

### Controls

| Key | Action |
|---|---|
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> / arrows | walk |
| <kbd>E</kbd> / <kbd>Space</kbd> | talk, read your desk, answer the phone, sit, feed the fish |
| Click | open a worker's panel |
| <kbd>Esc</kbd> | leave the reply box, then close the panel |

## How it works

```mermaid
flowchart LR
  A["claude agents --json<br/>(every 3s)"] --> S[server.js]
  T["Session transcripts<br/>~/.claude/projects"] --> S
  H["Hooks on other machines<br/>POST /api/signal"] -. Tailscale .-> S
  R["Receptionist session<br/>ListAgents"] -.-> S
  S --> UI["Browser<br/>127.0.0.1:4777"]
  UI -- "reply" --> I["iTerm2 tab<br/>(AppleScript)"]
```

- **Sessions on this Mac** come from `claude agents --json`, with titles and conversations read from the local transcripts.
- **Sessions on other machines** can come from two places:
  1. **Hooks (recommended, no token cost).** Point Claude Code hooks on the other machine at `POST /api/signal` with the header `X-Office-Key` (the key is created in `data/signal_key.txt`). The server also listens on the Mac's [Tailscale](https://tailscale.com) address for signals only, so this works across networks.
  2. **Receptionist.** A Claude Code session with Remote Control on runs `ListAgents` and pipes the rows into `python3 update_remote.py`. This works without setup but costs a Claude turn per refresh.

## Privacy and security

- The office UI binds to `127.0.0.1` only, checks the `Host` header and requires a random per-run token, so other websites can't call it.
- The Tailscale listener serves `/api/signal` only, and only with the secret key.
- Session data, keys and state live in `data/`, which is git-ignored.

## Art

The pixel art is **not included** in this repository. It comes from the **Cozy Office & Workplace** pack by **Coppercrumb Studio**, whose licence allows using it in your own projects but not sharing the loose files. Buy the pack, then run `tools/setup_assets.py` with the zip. The script installs the sprites and builds the custom CEO suite, the boss character and the night-time windows.

## Project layout

```
server.js               local server: roster, transcripts, iTerm2 bridge, signals
public/index.html       the whole game: rendering, pathfinding, worker behaviour, UI
tools/setup_assets.py   installs the art from your copy of the pack
tools/build_ceo.py      builds the CEO suite, night windows and lighting
update_remote.py        receptionist helper for sessions on other machines
```

## Licence

Code is released under the [MIT licence](LICENSE). The art belongs to Coppercrumb Studio and is not covered by it.

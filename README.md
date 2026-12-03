<div align="center">

# Corner Office

**A pixel-art office for your Claude Code sessions.**
Every active session is a worker. Walk around as the boss, see who's busy, who's done and who needs you, and talk to them.

![License: MIT](https://img.shields.io/badge/license-MIT-f2b84b?style=flat-square)
![Platform: macOS](https://img.shields.io/badge/platform-macOS-1f1d26?style=flat-square&logo=apple)
![Node 18+](https://img.shields.io/badge/node-18%2B-6fd39a?style=flat-square&logo=node.js&logoColor=white)
![No dependencies](https://img.shields.io/badge/dependencies-0-93a6cc?style=flat-square)

<img src="docs/screenshots/office-day.png" alt="The office during the day: CEO office with the office manager, Executive Suite, Break Room with guests, and Meeting Room" width="100%">

<sub>Unofficial fan project. Not affiliated with or endorsed by Anthropic.</sub>

</div>

---

## Why

When you run several Claude Code sessions at once, it's easy to lose track of which one finished, which one is waiting on a question, and which one is stuck on a permission prompt. Corner Office turns that into something you can see at a glance: an office where your sessions are people.

## Features

<table>
<tr>
<td width="50%" valign="top">

### 🧑‍💼 Sessions become workers
Each active Claude Code session on your Mac gets a name tag and a desk anywhere in the office: the Executive Suite or the Meeting Room. Working sessions type at their desk. After finishing, or while you're talking to them, they stay at their desk for a while; later they grab coffee, play ping-pong or nap in the break room. Closed sessions walk out.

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
Walk up and press **E** to read the conversation. Replies are typed straight into the session's iTerm2 tab. Paste or drop images (⌘V) and use **/** commands with autocomplete, just like in the terminal.

### 📊 Plan usage
Your current session and weekly usage, styled like Claude Code's `/usage`, sit in the corner of the office (setup below).

### 🗂️ Your office manager
Pick any worker and press **Make office manager** in their panel. They move to the desk in the corner of your office and stay in your office. They work at their desk and stretch their legs at the fridge, the fish tank or the sofa. They tell you when someone needs you and open with a briefing when you talk to them. Their name tag is coral.

### ➕ Hire from the office
Press **+ Hire**, pick a project folder and (optionally) a first task. A new iTerm2 tab opens with Claude Code running, and the new worker walks in to find a desk.

### ☕ Guests
Visitors with a **Guest** tag hang out in the break room with coffee and ping-pong, so the office never feels empty. They never use the office rooms. Set how many (0–8) with the **− / +** buttons in the header.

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

<img src="docs/screenshots/worker-panel.png" alt="Worker panel showing a conversation about release notes, with a reply box, Sign off button and the plan usage panel" width="100%">

## Quick start

```bash
git clone https://github.com/calvinlinardy/corner-office.git
cd corner-office
npm start
```

Then open **<http://127.0.0.1:4777>**. Add `?demo` to the URL to see the office with made-up sessions.

### Requirements

| | |
|---|---|
| **macOS** with [iTerm2](https://iterm2.com) | replies and "Open terminal" use iTerm2 AppleScript |
| **Node.js 18+** | no npm packages needed |
| **Claude Code** | expected at `~/.local/bin/claude`, or set `CLAUDE_BIN` |

### Plan usage bars (optional)

Claude Code passes your plan usage to your [status line](https://code.claude.com/docs/en/statusline) script (Pro and Max plans). Paste the two lines from [`tools/statusline-usage.sh`](tools/statusline-usage.sh) into your status line script, right after it reads its input (`input=$(cat)`). They save the numbers to `~/.claude/office-usage.json`, and the bars appear after the next Claude reply in any session. Needs `jq`.

### Controls

| Key | Action |
|---|---|
| <kbd>W</kbd> <kbd>A</kbd> <kbd>S</kbd> <kbd>D</kbd> / arrows | walk |
| <kbd>E</kbd> / <kbd>Space</kbd> | talk, read your desk, answer the phone, sit in your chair or on the sofa, feed the fish |
| Click | open a worker's panel |
| <kbd>Esc</kbd> / click outside | leave the reply box, then close the panel |
| **+ Hire** | start a new Claude Code session in a new iTerm2 tab |

## How it works

```mermaid
flowchart LR
  A["claude agents --json<br/>(every 3s)"] --> S[server.js]
  T["Session transcripts<br/>~/.claude/projects"] --> S
  S --> UI["Browser<br/>127.0.0.1:4777"]
  UI -- "reply" --> I["iTerm2 tab<br/>(AppleScript)"]
```

- The server lists the Claude Code sessions running on this Mac with `claude agents --json`, and reads each session's title and conversation from its local transcript.
- Background sessions and sessions with no real conversation yet are left out.
- Replies are typed into the session's own iTerm2 tab, exactly as if you typed them. Slash commands work the same way; ones that open a menu (like `/model`) switch you to the iTerm tab.
- Pasted images are saved to a private temp folder and their file path is added to your message, which Claude Code reads as an image. They're deleted after a week.
- **+ Hire** opens a new iTerm2 tab, `cd`s into the folder you chose and runs `claude` (with your first task, if you gave one).
- Nothing leaves your machine, and the office itself uses no Claude tokens: it only reads what Claude Code already writes to disk. (Hired workers are normal Claude Code sessions.)

> **Scope:** Corner Office shows the sessions on the machine it runs on. Sessions on other computers or in Remote Control aren't shown, since there's no public API for them.

## Privacy and security

- The server binds to `127.0.0.1` only, checks the `Host` header and requires a random per-run token, so other websites can't call it.
- It makes no network requests of its own.

## Art and credits

Pixel art: **Cozy Office & Workplace by Coppercrumb Studio.** Thank you!

The art used by the app ships as a single packed sprite atlas (`public/atlas/`), as part of this project, under Coppercrumb Studio's licence. It is **not** covered by the MIT licence, and it isn't offered as an asset pack: please don't extract it for other projects. If you'd like the art for your own work, buy the pack from Coppercrumb Studio.

<details>
<summary>Maintainers: rebuilding the atlas from the pack</summary>

```bash
pip3 install pillow
python3 tools/setup_assets.py ~/Downloads/coppercrumb_cozy_office_workplace_v1.0.zip   # unpacks into public/assets (git-ignored)
python3 tools/build_atlas.py                                                            # packs what the app uses into public/atlas
```

`setup_assets.py` also builds the custom CEO suite, the boss character and the night-time windows (`tools/build_ceo.py`).
</details>

## Project layout

```
server.js                 local server: session roster, transcripts, iTerm2 bridge
public/index.html         the whole game: rendering, pathfinding, worker behaviour, UI
public/atlas/             packed sprite atlas + room layouts
tools/build_atlas.py      packs the sprites the app uses into the atlas
tools/setup_assets.py     unpacks the purchased pack (maintainers only)
tools/build_ceo.py        builds the CEO suite, night windows and lighting
tools/frame_screenshot.py frames README screenshots
```

## Licence

Code is released under the [MIT licence](LICENSE). The pixel art belongs to Coppercrumb Studio and is included under their licence, not the MIT licence.

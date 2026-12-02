// Claude Office — local server. The office UI binds to 127.0.0.1 only.
// Run: node server.js   then open http://127.0.0.1:4777
const http = require('http');
const fs = require('fs');
const path = require('path');
const os = require('os');
const crypto = require('crypto');
const { execFile } = require('child_process');

const PORT = Number(process.env.PORT || 4777);
const HOST = '127.0.0.1';
const HOME = os.homedir();
const CLAUDE_DIR = path.join(HOME, '.claude');
const CLAUDE_BIN = process.env.CLAUDE_BIN || path.join(HOME, '.local/bin/claude');
const PUBLIC = path.join(__dirname, 'public');
// Random per-run token: stops other websites in your browser from calling this server.
const TOKEN = crypto.randomBytes(16).toString('hex');

// ---------- helpers ----------
const run = (cmd, args, timeout = 8000) => new Promise((resolve) => {
  execFile(cmd, args, { timeout, maxBuffer: 4 * 1024 * 1024 }, (err, stdout, stderr) =>
    resolve({ err, out: String(stdout || '').trim(), errOut: String(stderr || '').trim() }));
});
const normStatus = (s) => {
  s = String(s || '').toLowerCase();
  if (/busy|running|working|active/.test(s)) return 'working';
  if (/block|wait|need|permission/.test(s)) return 'blocked';
  return 'idle';
};

// ---------- local roster (claude agents --json, every 3s) ----------
let local = { at: 0, list: [], error: null };
async function refreshLocal() {
  const r = await run(CLAUDE_BIN, ['agents', '--json']);
  if (r.err) { local.error = r.errOut || r.err.message; return; }
  try { local = { at: Date.now(), list: JSON.parse(r.out), error: null }; } catch (e) { local.error = 'bad JSON from claude agents'; }
}
refreshLocal();
setInterval(refreshLocal, 3000);

const sessionMeta = (pid) => {
  try { return JSON.parse(fs.readFileSync(path.join(CLAUDE_DIR, 'sessions', pid + '.json'), 'utf8')); } catch { return {}; }
};

function transcriptPath(sessionId, cwd) {
  if (!sessionId) return null;
  const projects = path.join(CLAUDE_DIR, 'projects');
  if (cwd) {
    const p = path.join(projects, cwd.replace(/[^a-zA-Z0-9]/g, '-'), sessionId + '.jsonl');
    if (fs.existsSync(p)) return p;
  }
  try {
    for (const d of fs.readdirSync(projects)) {
      const q = path.join(projects, d, sessionId + '.jsonl');
      if (fs.existsSync(q)) return q;
    }
  } catch {}
  return null;
}

function readTail(file, maxBytes = 1_500_000) {
  const st = fs.statSync(file);
  const start = Math.max(0, st.size - maxBytes);
  const buf = Buffer.alloc(st.size - start);
  const fd = fs.openSync(file, 'r');
  fs.readSync(fd, buf, 0, buf.length, start);
  fs.closeSync(fd);
  const lines = buf.toString('utf8').split('\n');
  if (start > 0) lines.shift();
  const entries = [];
  for (const l of lines) { if (l.trim()) { try { entries.push(JSON.parse(l)); } catch {} } }
  return { entries, mtime: st.mtimeMs };
}

const titleCache = new Map(); // file -> {mtime, info}
const hasChat = new Set();     // files known to contain a real conversation
function sessionTitle(file) {
  try {
    const mtime = fs.statSync(file).mtimeMs;
    const c = titleCache.get(file);
    if (c && c.mtime === mtime) return c.info;
    const { entries } = readTail(file, 600_000);
    let title = null, custom = null, userMsgs = 0, lastUserAt = 0, replyAt = 0, replyText = '';
    for (const e of entries) {
      const at = Date.parse(e.timestamp || '') || 0;
      if (e.type === 'assistant' && Array.isArray(e.message?.content) && e.message.content.some(b => b.type === 'text' && b.text?.trim())) { replyAt = at; replyText = e.message.content.filter(b => b.type === 'text').map(b => b.text).join('\n'); }
      if (e.type === 'ai-title' && e.aiTitle) title = e.aiTitle;
      if (e.type === 'custom-title' && (e.customTitle || e.title)) custom = e.customTitle || e.title;
      if (e.type === 'user' && !e.isMeta && e.message) {
        const c = e.message.content;
        const txt = typeof c === 'string' ? c : Array.isArray(c) ? c.filter(b => b.type === 'text').map(b => b.text).join(' ') : '';
        if (stripNoise(txt)) { userMsgs++; lastUserAt = at; }
      }
    }
    if (replyAt < lastUserAt) replyAt = 0;               // latest message is yours, no reply yet
    if (!userMsgs && hasChat.has(file)) userMsgs = 1;
    if (!userMsgs && fs.statSync(file).size > 600_000) {      // long session: look further back once
      const { entries: all } = readTail(file, 64_000_000);
      for (const e of all) {
        if (e.type === 'ai-title' && e.aiTitle && !title) title = e.aiTitle;
        if (e.type === 'user' && !e.isMeta && e.message) {
          const c = e.message.content;
          const txt = typeof c === 'string' ? c : Array.isArray(c) ? c.filter(b => b.type === 'text').map(b => b.text).join(' ') : '';
          if (stripNoise(txt)) { userMsgs = 1; break; }
        }
      }
    }
    if (userMsgs) hasChat.add(file);
    const info = { title: custom || title, userMsgs, replyAt, replyQ: replyAt ? asksQuestion(replyText) : false };
    titleCache.set(file, { mtime, info });
    return info;
  } catch { return { title: null, userMsgs: 0 }; }
}

// does Claude's reply end by asking you something? (last couple of lines contain a question)
function asksQuestion(t) {
  const lines = String(t || '').replace(/```[\s\S]*?```/g, '').split('\n').map(l => l.trim()).filter(Boolean);
  return lines.slice(-2).some(l => /\?["')*_`]*\s*$/.test(l) || /\?\s/.test(l));
}

const stripNoise = (t) => String(t || '')
  .replace(/<system-reminder>[\s\S]*?<\/system-reminder>/g, '')
  .replace(/<(local-command-stdout|command-message|command-args)>[\s\S]*?<\/\1>/g, '')
  .replace(/<command-name>([\s\S]*?)<\/command-name>/g, '$1')
  .trim();

function toolSummary(b) {
  const i = b.input || {};
  const bit = i.description || i.command || i.file_path || i.pattern || i.query || i.url || i.prompt || '';
  return (b.name || 'tool') + (bit ? ' · ' + String(bit).replace(/\s+/g, ' ').slice(0, 90) : '');
}

function transcript(file, limit = 80) {
  const { entries } = readTail(file);
  const out = [];
  for (const e of entries) {
    if (e.isMeta || e.isSidechain) continue;
    const ts = e.timestamp || null;
    if (e.type === 'user' && e.message) {
      const c = e.message.content;
      if (typeof c === 'string') {
        const t = stripNoise(c); if (t) out.push({ role: 'user', text: t, ts });
      } else if (Array.isArray(c)) {
        for (const b of c) if (b.type === 'text') { const t = stripNoise(b.text); if (t) out.push({ role: 'user', text: t, ts }); }
      }
    } else if (e.type === 'assistant' && e.message && Array.isArray(e.message.content)) {
      for (const b of e.message.content) {
        if (b.type === 'text' && b.text && b.text.trim()) out.push({ role: 'claude', text: b.text.trim(), ts });
        else if (b.type === 'tool_use') out.push({ role: 'tool', text: toolSummary(b), ts });
      }
    }
  }
  return out.slice(-limit);
}

function roster() {
  const workers = [];
  for (const a of local.list) {
    if (a.kind !== 'interactive') continue;               // background sessions are hidden
    const meta = a.pid ? sessionMeta(a.pid) : {};
    const file = transcriptPath(a.sessionId, a.cwd);
    const info = file ? sessionTitle(file) : { title: null, userMsgs: 0 };
    const hired = hires.find(h => h.cwd === a.cwd && (a.startedAt || 0) >= h.at - 5000 && (a.startedAt || 0) <= h.at + 120000);
    if (!info.userMsgs && !hired) continue;               // no real conversation yet (new hires still show up)
    const title = info.title;
    const derived = a.kind !== 'background' && (meta.nameSource === 'derived' || !meta.nameSource);
    const raw = a.status || a.state || 'idle';
    workers.push({
      id: 'local:' + (a.sessionId || a.id),
      where: 'local',
      name: !info.userMsgs ? 'New hire, waiting for a first task' : derived && title ? title : (a.name || title || 'Session'),
      handle: a.name || a.id, kind: a.kind,
      status: normStatus(raw), rawStatus: raw,
      pid: a.pid || null, bgId: a.kind === 'background' ? a.id : null,
      sessionId: a.sessionId || null, cwd: a.cwd || null, startedAt: a.startedAt || null,
      webUrl: meta.bridgeSessionId ? 'https://claude.ai/code/' + meta.bridgeSessionId : null,
      chat: a.kind === 'interactive' && (!!file || !!hired),
      replyAt: info.replyAt || 0, replyQ: !!info.replyQ,
    });
  }
  return {
    workers,
    localUpdatedAt: local.at, localError: local.error,
  };
}

// ---------- iTerm2 control ----------
async function ttyOf(pid) {
  const r = await run('ps', ['-o', 'tty=', '-p', String(pid)]);
  const t = r.out.trim();
  return t && t !== '??' ? '/dev/' + t : null;
}
const FIND = `
on findSession(targetTty)
  tell application "iTerm2"
    repeat with w in windows
      repeat with t in tabs of w
        repeat with s in sessions of t
          if tty of s is targetTty then return {w, t, s}
        end repeat
      end repeat
    end repeat
  end tell
  return missing value
end findSession
`;
const TYPE_SCRIPT = FIND + `
on run argv
  set targetTty to item 1 of argv
  set msg to item 2 of argv
  set useBracket to item 3 of argv
  set found to findSession(targetTty)
  if found is missing value then return "notfound"
  set s to item 3 of found
  tell application "iTerm2"
    if useBracket is "1" then
      set esc to ASCII character 27
      tell s to write text (esc & "[200~" & msg & esc & "[201~") newline no
    else
      tell s to write text msg newline no
    end if
    delay 0.35
    tell s to write text (ASCII character 13) newline no
  end tell
  return "ok"
end run`;
const FOCUS_SCRIPT = FIND + `
on run argv
  set found to findSession(item 1 of argv)
  if found is missing value then return "notfound"
  tell application "iTerm2"
    tell (item 1 of found) to select
    tell (item 2 of found) to select
    tell (item 3 of found) to select
    activate
  end tell
  return "ok"
end run`;
const ATTACH_SCRIPT = `
on run argv
  tell application "iTerm2"
    create window with default profile command (item 1 of argv)
    activate
  end tell
  return "ok"
end run`;

// Hire: open a new iTerm2 tab (or window) in a folder and start Claude Code there
const HIRE_SCRIPT = `
on run argv
  tell application "iTerm2"
    if (count of windows) is 0 then
      set w to (create window with default profile)
    else
      set w to current window
      tell w to create tab with default profile
    end if
    tell current session of w to write text (item 1 of argv)
  end tell
  return "ok"
end run`;
const hires = [];                       // {cwd, at}: sessions started from the office show up before their first message
const shq = (s) => "'" + String(s).replace(/'/g, "'\\''") + "'";
function resolveDir(d) {
  d = String(d || '').trim() || HOME;
  if (d === '~' || d.startsWith('~/')) d = path.join(HOME, d.slice(1));
  if (!path.isAbsolute(d)) d = path.join(HOME, d);
  d = path.resolve(d);
  try { if (fs.statSync(d).isDirectory()) return fs.realpathSync(d); } catch {}
  return null;
}

const findLocal = (pred) => local.list.find(pred);

// ---------- HTTP ----------
function send(res, code, body, type = 'application/json') {
  res.writeHead(code, { 'Content-Type': type, 'Cache-Control': 'no-store', 'X-Content-Type-Options': 'nosniff' });
  res.end(typeof body === 'string' ? body : JSON.stringify(body));
}
function readBody(req) {
  return new Promise((resolve) => {
    let d = '';
    req.on('data', (c) => { d += c; if (d.length > 100_000) req.destroy(); });
    req.on('end', () => { try { resolve(JSON.parse(d || '{}')); } catch { resolve({}); } });
  });
}

const server = http.createServer(async (req, res) => {
  const hostOk = [`127.0.0.1:${PORT}`, `localhost:${PORT}`].includes(req.headers.host);
  if (!hostOk) return send(res, 403, { error: 'bad host' });
  const url = new URL(req.url, `http://${req.headers.host}`);

  if (req.method === 'GET' && (url.pathname === '/' || url.pathname === '/index.html')) {
    const html = fs.readFileSync(path.join(PUBLIC, 'index.html'), 'utf8').replace('__OFFICE_TOKEN__', TOKEN);
    return send(res, 200, html, 'text/html; charset=utf-8');
  }

  if (req.method === 'GET' && url.pathname.startsWith('/atlas/')) {
    const rel = decodeURIComponent(url.pathname.slice(1));
    const file = path.resolve(PUBLIC, rel);
    if (!file.startsWith(path.join(PUBLIC, 'atlas') + path.sep) || !/\.(png|json)$/.test(file) || !fs.existsSync(file))
      return send(res, 404, { error: 'not found' });
    res.writeHead(200, { 'Content-Type': file.endsWith('.png') ? 'image/png' : 'application/json', 'Cache-Control': 'max-age=3600' });
    return fs.createReadStream(file).pipe(res);
  }
  if (!url.pathname.startsWith('/api/')) return send(res, 404, { error: 'not found' });
  if (req.headers['x-office-token'] !== TOKEN) return send(res, 401, { error: 'bad token — reload the page' });

  try {
    if (req.method === 'GET' && url.pathname === '/api/roster') return send(res, 200, roster());

    if (req.method === 'GET' && url.pathname === '/api/transcript') {
      const sid = url.searchParams.get('sessionId') || '';
      const a = findLocal((x) => x.sessionId === sid);
      if (!a) return send(res, 404, { error: 'not an active local session' });
      const file = transcriptPath(a.sessionId, a.cwd);
      if (!file) return send(res, 404, { error: 'no transcript yet' });
      return send(res, 200, { messages: transcript(file) });
    }

    if (req.method === 'POST' && url.pathname === '/api/send') {
      const { pid, text } = await readBody(req);
      const a = findLocal((x) => x.pid === Number(pid) && x.kind === 'interactive');
      if (!a) return send(res, 404, { error: 'session not active' });
      const msg = String(text || '').replace(/\r\n?/g, '\n').trim();
      if (!msg) return send(res, 400, { error: 'empty message' });
      if (msg.length > 8000) return send(res, 400, { error: 'message too long' });
      const tty = await ttyOf(a.pid);
      if (!tty) return send(res, 404, { error: 'no terminal found for this session' });
      const r = await run('osascript', ['-e', TYPE_SCRIPT, tty, msg, msg.includes('\n') ? '1' : '0'], 15000);
      if (r.err) return send(res, 500, { error: r.errOut || r.err.message });
      if (r.out !== 'ok') return send(res, 404, { error: 'This session is not in an iTerm2 tab (VS Code or another terminal?)' });
      return send(res, 200, { ok: true });
    }

    if (req.method === 'POST' && url.pathname === '/api/focus') {
      const { pid } = await readBody(req);
      const a = findLocal((x) => x.pid === Number(pid));
      if (!a) return send(res, 404, { error: 'session not active' });
      const tty = await ttyOf(a.pid);
      if (!tty) return send(res, 404, { error: 'no terminal found' });
      const r = await run('osascript', ['-e', FOCUS_SCRIPT, tty]);
      if (r.err) return send(res, 500, { error: r.errOut || r.err.message });
      if (r.out !== 'ok') return send(res, 404, { error: 'This session is not in an iTerm2 tab' });
      return send(res, 200, { ok: true });
    }

    if (req.method === 'GET' && url.pathname === '/api/folders') {
      const seen = new Set([...hires.map(h => h.cwd).reverse(), ...local.list.filter(a => a.kind === 'interactive').map(a => a.cwd), HOME].filter(Boolean));
      return send(res, 200, { folders: [...seen].slice(0, 12).map(f => f.startsWith(HOME) ? '~' + f.slice(HOME.length) : f), home: '~' });
    }

    if (req.method === 'POST' && url.pathname === '/api/hire') {
      const { folder, task } = await readBody(req);
      const dir = resolveDir(folder);
      if (!dir) return send(res, 400, { error: 'That folder doesn’t exist' });
      const t = String(task || '').replace(/\r\n?/g, '\n').trim();
      if (t.length > 4000) return send(res, 400, { error: 'task too long' });
      const cmd = `cd ${shq(dir)} && ${shq(CLAUDE_BIN)}` + (t ? ' ' + shq(t) : '');
      const r = await run('osascript', ['-e', HIRE_SCRIPT, cmd], 15000);
      if (r.err) return send(res, 500, { error: r.errOut || r.err.message });
      hires.push({ cwd: dir, at: Date.now() }); if (hires.length > 20) hires.shift();
      return send(res, 200, { ok: true, cwd: dir });
    }

    if (req.method === 'POST' && url.pathname === '/api/attach') {
      const { bgId } = await readBody(req);
      const a = findLocal((x) => x.kind === 'background' && x.id === bgId);
      if (!a || !/^[0-9a-zA-Z_-]{4,40}$/.test(bgId)) return send(res, 404, { error: 'background session not found' });
      const r = await run('osascript', ['-e', ATTACH_SCRIPT, `${CLAUDE_BIN} attach ${bgId}`]);
      if (r.err) return send(res, 500, { error: r.errOut || r.err.message });
      return send(res, 200, { ok: true });
    }

    return send(res, 404, { error: 'not found' });
  } catch (e) {
    return send(res, 500, { error: String(e.message || e) });
  }
});

server.listen(PORT, HOST, () => {
  console.log(`Claude Office running → http://${HOST}:${PORT}`);
});



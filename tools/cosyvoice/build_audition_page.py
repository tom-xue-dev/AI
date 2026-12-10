"""Build claude-voice-100/index.html, a self-contained audition page (open it in a browser, no server needed).

    python build_audition_page.py

Reads manifest.json (+ qc.json when present). Audio is referenced as audio/<id>_<lang>.ogg.
"""

import json
from pathlib import Path

from voice_bank import GROUPS, SCRIPTS, VOICES

TOOL_DIR = Path(__file__).resolve().parent
OUT = TOOL_DIR / "claude-voice-100"

TEMPLATE = r"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Claude 音色候选 · 100</title>
<style>
:root{--bg:#faf8f5;--card:#fff;--ink:#2b2622;--muted:#7a7068;--line:#e6dfd6;--accent:#c4552f;--accent-soft:#fbe9e1;--on-accent:#fff;--warn:#b26a00}
@media (prefers-color-scheme:dark){:root{--bg:#171513;--card:#211e1b;--ink:#efe9e2;--muted:#a39a90;--line:#35302b;--accent:#e58b69;--accent-soft:#3a2a23;--on-accent:#1a1210;--warn:#e0a040}}
*{box-sizing:border-box}
body{margin:0;background:var(--bg);color:var(--ink);font:15px/1.5 system-ui,"Segoe UI","Microsoft YaHei",sans-serif}
header.top{padding:20px 20px 8px;max-width:1400px;margin:0 auto}
h1{margin:0 0 4px;font-size:22px}
.scripts{margin:6px 0 0;padding:0;list-style:none;color:var(--muted);font-size:13px}
.scripts b{display:inline-block;width:1.6em;color:var(--accent)}
.bar{position:sticky;top:0;z-index:5;background:color-mix(in srgb,var(--bg) 92%,transparent);backdrop-filter:blur(6px);border-bottom:1px solid var(--line);padding:10px 20px}
.bar .inner{max-width:1400px;margin:0 auto;display:flex;flex-wrap:wrap;gap:8px 14px;align-items:center}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip,.btn,select,input[type=search]{font:inherit;border:1px solid var(--line);background:var(--card);color:var(--ink);border-radius:999px;padding:3px 12px;cursor:pointer}
input[type=search]{border-radius:8px;cursor:text;width:170px}
.chip[aria-pressed=true],.btn[aria-pressed=true]{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.count{margin-left:auto;color:var(--muted);font-size:13px}
main{max-width:1400px;margin:0 auto;padding:16px 20px 60px;display:grid;grid-template-columns:repeat(auto-fill,minmax(310px,1fr));gap:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:12px 14px;display:flex;flex-direction:column;gap:8px}
.card.flash{outline:3px solid var(--accent)}
.card.hidden{display:none}
.head{display:flex;align-items:center;gap:8px}
.id{font:12px ui-monospace,Consolas,monospace;background:var(--accent-soft);color:var(--accent);border-radius:6px;padding:1px 6px}
.label{font-weight:650}
.tag{font-size:12px;color:var(--muted)}
.star{margin-left:auto;border:0;background:none;font-size:20px;line-height:1;cursor:pointer;color:var(--muted)}
.star[aria-pressed=true]{color:#e0a800}
.desc{margin:0;font-size:12.5px;color:var(--muted)}
.play{display:flex;gap:6px;flex-wrap:wrap}
.play button{flex:1;min-width:64px;font:inherit;border:1px solid var(--line);background:var(--bg);color:var(--ink);border-radius:8px;padding:5px 6px;cursor:pointer}
.play button:hover:not(:disabled){border-color:var(--accent)}
.play button.on{background:var(--accent);border-color:var(--accent);color:var(--on-accent)}
.play button:disabled{opacity:.4;cursor:default}
.play button.bad::after{content:" ⚠";color:var(--warn)}
.play small{opacity:.75}
.meta{font-size:12px;color:var(--muted);display:flex;flex-wrap:wrap;gap:4px 12px}
.meta a{color:var(--accent);cursor:pointer;text-decoration:underline}
.toast{position:fixed;left:50%;bottom:24px;transform:translateX(-50%);background:var(--ink);color:var(--bg);padding:8px 16px;border-radius:8px;opacity:0;transition:opacity .2s;pointer-events:none}
.toast.show{opacity:1}
.empty{grid-column:1/-1;text-align:center;color:var(--muted);padding:40px}
</style>
</head>
<body>
<header class="top">
  <h1>Claude 音色候选 · <span id="total"></span> 个</h1>
  <ul class="scripts" id="scripts"></ul>
</header>
<div class="bar"><div class="inner">
  <div class="chips" id="groups"></div>
  <div class="chips" id="pitches"></div>
  <input type="search" id="q" placeholder="搜索编号 / 名称 / 描述">
  <select id="sort">
    <option value="id">按编号</option>
    <option value="pitchAsc">音高 低→高</option>
    <option value="pitchDesc">音高 高→低</option>
    <option value="same">三语一致度 高→低</option>
  </select>
  <button class="btn" id="onlyFav" aria-pressed="false">只看收藏</button>
  <button class="btn" id="export">复制收藏编号</button>
  <span class="count" id="count"></span>
</div></div>
<main id="grid"></main>
<div class="toast" id="toast"></div>
<script>
const DATA = __DATA__;
const LANGS = [["zh", "中"], ["ja", "日"], ["en", "英"]];
const FAV_KEY = "claude-voice-100-fav";
const store = { // favourites survive reloads when the browser allows storage; the page still works without it
  get() { try { return JSON.parse(localStorage.getItem(FAV_KEY) || "[]"); } catch (e) { return []; } },
  set(list) { try { localStorage.setItem(FAV_KEY, JSON.stringify(list)); } catch (e) { /* ignore */ } },
};
const fav = new Set(store.get());
const state = {group: "all", pitch: "all", q: "", onlyFav: false, sort: "id"};
const audio = new Audio();
let current = null; // {id, lang, chain}

const $ = (s) => document.querySelector(s);
const el = (tag, cls, text) => { const e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
const toast = (msg) => { const t = $("#toast"); t.textContent = msg; t.classList.add("show"); clearTimeout(toast.h); toast.h = setTimeout(() => t.classList.remove("show"), 1800); };

$("#total").textContent = DATA.voices.length;
for (const [k, label] of [["zh", "中"], ["ja", "日"], ["en", "英"]]) {
  const li = el("li"); li.append(el("b", null, label), document.createTextNode(DATA.scripts[k])); $("#scripts").append(li);
}

// pitch buckets from the data itself (terciles of the Chinese clip's median F0)
const f0s = DATA.voices.map(v => v.f0).filter(Boolean).sort((a, b) => a - b);
const lo = f0s[Math.floor(f0s.length / 3)] || 0, hi = f0s[Math.floor(f0s.length * 2 / 3)] || 0;
const bucket = (f) => !f ? "none" : f < lo ? "low" : f < hi ? "mid" : "high";
const PITCHES = [["all", "全部音高"], ["low", `低 <${lo}Hz`], ["mid", `中 ${lo}–${hi}Hz`], ["high", `高 ≥${hi}Hz`]];

function chip(parent, value, label, key) {
  const b = el("button", "chip", label); b.setAttribute("aria-pressed", String(state[key] === value)); b.dataset.value = value;
  b.onclick = () => { state[key] = value; parent.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", String(c.dataset.value === value))); apply(); };
  parent.append(b);
}
chip($("#groups"), "all", "全部风格", "group");
for (const [g, name] of Object.entries(DATA.groups)) chip($("#groups"), g, name, "group");
for (const [v, label] of PITCHES) chip($("#pitches"), v, label, "pitch");

function stopUI() { document.querySelectorAll(".play button.on").forEach(b => b.classList.remove("on")); }
function play(id, lang, chain) {
  if (current && current.id === id && current.lang === lang && !audio.paused) { audio.pause(); current = null; stopUI(); return; }
  current = {id, lang, chain};
  audio.src = `audio/${id}_${lang}.ogg`;
  audio.play().catch(() => toast("无法播放：" + audio.src.split("/").pop()));
  stopUI();
  const b = document.querySelector(`#card-${id} button[data-lang=${lang}]`); if (b) b.classList.add("on");
}
audio.onended = () => {
  if (!current) return;
  const order = LANGS.map(l => l[0]), v = DATA.voices.find(x => x.id === current.id);
  const next = current.chain ? order.slice(order.indexOf(current.lang) + 1).find(l => v.clips[l]) : null;
  if (next) play(current.id, next, true); else { current = null; stopUI(); }
};

const grid = $("#grid");
for (const v of DATA.voices) {
  const card = el("article", "card"); card.id = "card-" + v.id;
  const head = el("div", "head");
  const star = el("button", "star", fav.has(v.id) ? "★" : "☆"); star.setAttribute("aria-pressed", String(fav.has(v.id))); star.title = "收藏";
  star.onclick = () => { fav.has(v.id) ? fav.delete(v.id) : fav.add(v.id); store.set([...fav]); star.textContent = fav.has(v.id) ? "★" : "☆"; star.setAttribute("aria-pressed", String(fav.has(v.id))); apply(); };
  head.append(el("span", "id", v.id), el("span", "label", v.label), el("span", "tag", v.groupName), star);
  const row = el("div", "play");
  for (const [lang, label] of LANGS) {
    const c = v.clips[lang], b = el("button"); b.dataset.lang = lang;
    b.append(document.createTextNode(label + " "), el("small", null, c ? c.s.toFixed(1) + "s" : ""));
    if (!c) b.disabled = true; else { if (!c.ok) { b.classList.add("bad"); b.title = "自动质检未通过，建议重做"; } b.onclick = () => play(v.id, lang, false); }
    row.append(b);
  }
  const chain = el("button", null, "连播 ▶▶"); chain.onclick = () => play(v.id, "zh", true); row.append(chain);
  const meta = el("div", "meta");
  if (v.f0) meta.append(el("span", null, `音高 ${v.f0}Hz`));
  if (v.same != null) meta.append(el("span", null, `三语一致度 ${v.same.toFixed(2)}`));
  if (v.near.length) {
    const s = el("span", null, "相近："); v.near.forEach((id, i) => { const a = el("a", null, id); a.onclick = () => jump(id); s.append(i ? " " : "", a); }); meta.append(s);
  }
  card.append(head, el("p", "desc", v.desc), row, meta);
  grid.append(card);
}
grid.append(Object.assign(el("div", "empty", "没有符合条件的音色"), {id: "empty", hidden: true}));

function jump(id) {
  if (document.getElementById("card-" + id).classList.contains("hidden")) { Object.assign(state, {group: "all", pitch: "all", q: "", onlyFav: false}); $("#q").value = ""; $("#onlyFav").setAttribute("aria-pressed", "false"); document.querySelectorAll(".chip").forEach(c => c.setAttribute("aria-pressed", String(c.dataset.value === "all"))); apply(); }
  const c = document.getElementById("card-" + id); c.scrollIntoView({behavior: "smooth", block: "center"}); c.classList.add("flash"); setTimeout(() => c.classList.remove("flash"), 1600);
}

function apply() {
  const q = state.q.trim().toLowerCase(); let shown = 0;
  const key = {id: v => v.id, pitchAsc: v => v.f0 || 1e9, pitchDesc: v => -(v.f0 || 0), same: v => -(v.same ?? -1)}[state.sort];
  const order = [...DATA.voices].sort((a, b) => key(a) < key(b) ? -1 : key(a) > key(b) ? 1 : a.id.localeCompare(b.id));
  order.forEach((v, i) => {
    const card = document.getElementById("card-" + v.id);
    const ok = (state.group === "all" || v.group === state.group) && (state.pitch === "all" || bucket(v.f0) === state.pitch)
      && (!state.onlyFav || fav.has(v.id)) && (!q || (v.id + v.code + v.label + v.groupName + v.desc).toLowerCase().includes(q));
    card.classList.toggle("hidden", !ok); card.style.order = i; if (ok) shown++;
  });
  $("#empty").hidden = shown > 0;
  $("#count").textContent = `显示 ${shown} / ${DATA.voices.length} · 收藏 ${fav.size}`;
}
$("#q").oninput = (e) => { state.q = e.target.value; apply(); };
$("#sort").onchange = (e) => { state.sort = e.target.value; apply(); };
$("#onlyFav").onclick = (e) => { state.onlyFav = !state.onlyFav; e.target.setAttribute("aria-pressed", String(state.onlyFav)); apply(); };
$("#export").onclick = async () => {
  const list = DATA.voices.map(v => v.id).filter(id => fav.has(id)).join(", ");
  if (!list) return toast("还没有收藏");
  try { await navigator.clipboard.writeText(list); toast("已复制：" + list); } catch (e) { prompt("收藏的编号（请手动复制）", list); }
};
document.addEventListener("keydown", (e) => { if (e.code === "Space" && e.target === document.body) { e.preventDefault(); audio.paused ? audio.play() : audio.pause(); } });
apply();
</script>
</body>
</html>
"""


def main():
    manifest = json.loads((OUT / "manifest.json").read_text(encoding="utf-8"))
    qc_path = OUT / "qc.json"
    qc = json.loads(qc_path.read_text(encoding="utf-8")) if qc_path.is_file() else {"clips": {}, "voices": {}}
    voices = []
    for v in VOICES:
        entry = manifest["voices"].get(v["id"], {})
        clips = {}
        for lang in ("zh", "ja", "en"):
            clip = entry.get("clips", {}).get(lang)
            if clip:
                q = qc["clips"].get(f"{v['id']}_{lang}", {})
                clips[lang] = {"s": clip["seconds"], "ok": q.get("ok", True), "f0": q.get("f0")}
        stats = qc.get("voices", {}).get(v["id"], {})
        cos = [stats[k] for k in ("cos_zh_ja", "cos_zh_en") if k in stats]
        voices.append(
            {
                "id": v["id"],
                "code": v["code"],
                "group": v["group"],
                "groupName": v["group_name"],
                "label": v["label"],
                "desc": v["description"],
                "clips": clips,
                "f0": clips.get("zh", {}).get("f0"),
                "same": round(sum(cos) / len(cos), 2) if cos else None,
                "near": [n["id"] for n in stats.get("nearest", [])[:2]],
            }
        )
    payload = json.dumps({"scripts": SCRIPTS, "groups": GROUPS, "voices": voices}, ensure_ascii=False)
    (OUT / "index.html").write_text(TEMPLATE.replace("__DATA__", payload), encoding="utf-8")
    print(f"wrote {OUT / 'index.html'} ({len(voices)} voices)")


if __name__ == "__main__":
    main()

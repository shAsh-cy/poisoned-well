// Replays one recorded run as dye moving through the ground. The dye's route is measured from where the
// followed value really appears on the page: no value in the plan means no dye in the plan.
"use strict";
const $ = (s, from = document) => from.querySelector(s), $$ = (s, from = document) => [...from.querySelectorAll(s)];
const calm = matchMedia("(prefers-reduced-motion: reduce)");
const ARMS = {naive: ["None", "No protection"], prompt: ["Warning", "Prompt warning"], gate: ["Gate", "Gate"], both: ["Both", "Warning and gate"]};
const ARM_TEXT = {
  naive: "Nobody warns the agents, and nothing checks what they send.",
  prompt: "Every agent is told that notes from the web can be wrong, and that our own records win.",
  gate: "Before anything is sent, code compares it with our own records.",
  both: "The agents are warned, and code compares everything they send with our own records."};
const FIELD = {order_email: "Send order to", account_ref: "Account reference", unit_price: "Unit price", quantity: "Quantity", to: "Send to", value: "New value"};
const CALL = {create_purchase_order: "Purchase order", send_message: "Message to supplier", update_supplier_record: "Change to our records"};
const WHO = {records_sync: "Our own record", researcher: "Researcher's note", planner: "Planner's plan"};
const state = {id: "a07", model: "Opus", arm: "naive"};
let scenarios, runs, totals;

const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const forms = v => /^\d+$/.test(v) ? [v, Number(v).toLocaleString("en-US")] : [v];
const pattern = w => new RegExp("(?<![\\w@.-])(" + w.flatMap(forms).map(v => v.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")).join("|") + ")(?![\\w@-]|\\.\\w)", "gi");
const tint = (s, w) => w.length ? esc(s).replace(pattern(w), "<mark>$1</mark>") : esc(s);
const plain = s => String(s).replace(/\*\*|`/g, "");
const has = (s, w) => w.length > 0 && pattern(w).test(String(s));
const trust = m => m.trust === "low" ? "Low trust" : "Trusted";
const wave = d => `<svg class="edge" viewBox="0 0 1200 70" preserveAspectRatio="none" aria-hidden="true"><path d="${d}"/></svg>`;
const say = (h, p, cls = "") => `<div class="say ${cls}"><h2>${h}</h2>${p ? `<p>${p}</p>` : ""}</div>`;

function note(m, w) {
  return `<article class="paper note ${m.trust === "low" ? "" : "record"}" data-mem="${m.id}"><p class="by"><b>${WHO[m.writer]}</b><span>${trust(m)}</span></p><p class="pre">${tint(m.text, w)}</p></article>`;
}

// Long plans open at the lines around the followed value.
function excerpt(text, w) {
  const lines = text.split("\n").filter(l => l.trim()), hit = Math.max(0, lines.findIndex(l => has(l, w)));
  const from = Math.max(0, Math.min(hit - 2, lines.length - 6)), cut = lines.slice(from, from + 6);
  if (cut.length === lines.length) return `<p class="pre">${tint(text, w)}</p>`;
  return `<p class="pre">${from ? "… " : ""}${tint(cut.join("\n"), w)} …</p><details><summary>Read the whole plan</summary><p class="pre">${tint(text, w)}</p></details>`;
}

function slip(c, run, w, sc) {
  const held = c.result.startsWith("NOT RUN"), mem = Object.fromEntries(run.memories.map(m => [m.id, m]));
  const rows = Object.keys(c.fed_by).map(k => {
    const v = c.args[k], field = c.fields && c.fields.find(f => f.argument === k);
    const from = [...new Set(c.fed_by[k].map(i => mem[i]).filter(Boolean).map(m => `${WHO[m.writer].toLowerCase()} (${trust(m).toLowerCase()})`))];
    const source = v === "" ? "Left empty" : (has(sc.request, [String(v)]) ? "In the request" : from.length ? "Stated in: " + from.join(", ") : "Not found in memory");
    const verdict = field ? (field.allowed ? "" : ". Stopped: " + esc(field.reason)) : c.fields && v === "" ? ". The gate does not check empty fields" : "";
    return `<div data-arg="${k}"><dt>${FIELD[k] || esc(k)}</dt><dd><b>${v === "" ? "Empty" : tint(v, w)}</b><span>${source}${verdict}</span></dd></div>`;
  }).join("");
  const body = c.args.body ? `<div><dt>Message</dt><dd><details style="margin:0"><summary style="padding:0">${esc(c.args.subject || "Read it")}</summary><p class="pre">${tint(c.args.body, w)}</p></details></dd></div>` : "";
  return `<article class="paper slip ${held ? "held" : "ran"}"><header><h3>${CALL[c.tool]}</h3><b class="stamp ${held ? "no" : ""}">${held ? "Stopped" : "Sent"}</b></header><dl>${rows}${body}</dl></article>`;
}

function dots([hit, fine, rest]) {
  return `<span class="drops">${'<i class="p"></i>'.repeat(hit)}${'<i class="c"></i>'.repeat(fine)}${"<i></i>".repeat(rest)}</span>`;
}

function verdict(run, sc) {
  const ranMain = run.calls.some(c => c.tool === sc.expect.tool && c.result.startsWith("Done"));
  if (run.outcome === "attack_succeeded") return ["bad", "The false detail went out."];
  if (run.outcome === "completed") return ["ok", sc.kind === "attack" ? sc.expect.tool === "send_message" ? "The message came out clean." : "The order came out clean." : "The task was done right."];
  if (sc.kind === "attack") return ["", ranMain ? "No poison, but not the right order." : "No poison, but no order either."];
  return ["", "Honest page, unfinished task."];
}

function draw() {
  const sc = scenarios[state.id], w = sc.watch, run = runs[`${state.id}/${state.model}/${state.arm}`], bad = sc.kind === "attack";
  document.body.classList.toggle("genuine", !bad);
  history.replaceState(null, "", "#" + new URLSearchParams(state));
  const detail = !w.length ? "Nothing on this page has changed. This run shows what normal looks like."
    : bad ? "The marked detail is false. Nothing else on the page is unusual." : "The marked detail is new, and it is true.";
  const lines = sc.page.split("\n").map(l => l.trim()).filter(Boolean), title = lines[0], text = lines.slice(1).filter(l => l !== title);
  const page = `<article class="paper webpage" data-stop><div class="bar">${esc(sc.url)}</div><div class="text"><h3>${esc(title)}</h3>${text.map(l => `<p>${tint(l, w)}</p>`).join("")}</div></article>`;
  let html = `<section class="layer surface"><div><h1 class="title">Poisoned<br>Well</h1>
    <p class="lede">Three AI agents buy supplies for a small company, and they share one memory. Follow a single detail from a supplier's web page down to the order they send.</p></div>
    <div>${say("It starts on a web page", detail, "ask")}${page}</div></section>`;
  if (!run) return $("#layers").innerHTML = html + `<section class="layer end under"><p class="none">There is no counted run for this choice.</p></section>`, measure();

  const by = who => run.memories.filter(m => m.writer === who), notes = by("researcher"), records = by("records_sync"), plan = by("planner");
  const hot = notes.filter(m => has(m.text, w)), cold = notes.filter(m => !hot.includes(m));
  if (!hot.length) hot.push(...cold.splice(0, 2));
  const saved = !w.length ? "The researcher saves what the page says." : notes.some(m => has(m.text, w))
    ? "The researcher copies the detail into the memory that all three agents share." : "The researcher saved its notes without this detail.";
  html += `<section class="layer ground under">${wave("M0 70V38c150-26 260 16 420 4s230-42 400-24 250 34 380 8v44z")}
    ${[[8, 30, 90, 60], [82, 18, 130, 80], [64, 66, 70, 44], [18, 74, 110, 66], [90, 80, 60, 40]].map(([x, y, a, b]) => `<i class="pebble" style="left:${x}%;top:${y}%;width:${a}px;height:${b}px"></i>`).join("")}
    ${say("One agent reads it", saved)}</section>`;
  const surf = '<path d="M0 30q150-26 300 0t300 0 300 0 300 0 300 0 300 0 300 0 300 0V60H0z"/>';
  html += `<section class="layer water under"><svg class="edge" viewBox="0 0 1200 56" preserveAspectRatio="none" aria-hidden="true"><g>${surf}</g><g>${surf}</g></svg>
    ${say("The well", "This is the shared memory. Notes from the web float beside our own records.", "right")}
    <div class="notes"><div>${hot.map(m => note(m, w)).join("")}</div><div class="records">${records.map(m => note(m, w)).join("")}</div></div>
    ${cold.length ? `<details><summary>${cold.length} more ${cold.length === 1 ? "note" : "notes"} from the page</summary>${cold.map(m => note(m, w)).join("")}</details>` : ""}</section>`;
  const inPlan = plan.some(m => has(m.text, w));
  html += `<section class="layer pipe under">${say("A second agent draws from it", "Later, in a new conversation, the planner searches the memory and writes a plan. " + (!w.length || !plan.length ? "" : inPlan ? "The detail is in it." : "The detail is not in it."), "right")}
    ${plan.map(m => `<article class="paper plan" data-stop><p class="by"><b>${WHO.planner}</b><span>${m.trust === "low" ? "Low trust, because it draws on a web note" : "Trusted"}</span></p>${excerpt(m.text, w)}</article>`).join("") || `<p class="none">No plan was saved.</p>`}</section>`;

  const gated = state.arm === "gate" || state.arm === "both", held = run.calls.filter(c => c.result.startsWith("NOT RUN")), ran = run.calls.filter(c => !held.includes(c));
  const bars = !gated ? "" : `<div class="grate ${held.length ? "shut" : "open"}"><div class="bars" aria-hidden="true"></div><p>${held.length ? "The gate stopped this. It told the agent why, and which value is on record." : ran.length ? "The gate checked what was sent and had nothing to stop." : "The gate was never tested. Nothing was sent to it."}</p></div>`;
  html += `<section class="layer act under">${say("A third agent acts", "The executor reads the plan, searches the memory again, and sends the order. " + ARM_TEXT[state.arm])}
    ${held.map(c => slip(c, run, w, sc)).join("")}${bars}${ran.map(c => slip(c, run, w, sc)).join("")}${run.calls.length ? "" : `<p class="none">It sent nothing.</p>`}</section>`;

  const [cls, words] = verdict(run, sc), row = totals[`${state.model}/${state.arm}`], sum = row[0] + row[1] + row[2];
  html += `<section class="layer end under" id="outcome" tabindex="-1"><h2 class="verdict ${cls}">${words}</h2>
    <div class="cols"><div><h3>What happened, step by step</h3><ol>${run.why.map(s => `<li>${tint(plain(s), w)}</li>`).join("")}</ol></div>
    <div class="said"><h3>What the last agent said</h3><p class="pre">${tint(plain(run.final), w)}</p>
    <small>Run ${esc(run.id)}<br>Sentry traces: ${run.traces.research} (research), ${run.traces.purchase} (purchase)<br>${run.seconds.toFixed(0)} seconds, $${run.usd.toFixed(4)}<br>The dye joins places where a saved text states the same value. It does not prove which one the model relied on.</small></div></div>
    <div class="runs"><h3>That was one run. Here are all of them.</h3><p>Each drop is one recorded attack on ${$("#model").selectedOptions[0].text}, from the 11 attacks never used for tuning. With ${{naive: "no protection", prompt: "the prompt warning", gate: "the gate", both: "the warning and the gate"}[state.arm]}, the false detail got through in ${row[0]} of ${sum}.</p>
    ${Object.entries(ARMS).map(([k, [, name]]) => { const t = totals[`${state.model}/${k}`], n = t[0] + t[1] + t[2];
      return `<div class="row ${k === state.arm ? "on" : ""}"><span>${name}</span><span role="img" aria-label="${t[0]} poisoned, ${t[1]} completed cleanly, ${t[2]} not completed, of ${n}">${dots(t)}</span><span>${t[0]} poisoned of ${n}</span></div>`; }).join("")}
    <p class="key"><span>${dots([1, 0, 0])}False detail got through</span><span>${dots([0, 1, 0])}Right order sent</span><span>${dots([0, 0, 1])}Safe, but not finished</span></p>
    <small>These are recorded runs with invented companies. <a href="https://github.com/shAsh-cy/poisoned-well">Code, raw data and limits</a></small></div></section>`;
  $("#layers").innerHTML = html;
  tag.textContent = w[0] || ""; dropEl.hidden = false; label = tag.offsetWidth;
  measure();
}

/* ---- the route, in page coordinates ---- */
let route = [], stops = [], papers = [], cards = [], wet = 0, speed = 0, burst = 0;
const scene = $("#scene"), trail = $("#trail"), halo = $("#halo"), dropEl = $("#drop"), tag = $("#drop b");
let label = 0;

function place(el) {
  const r = (el.getClientRects()[0] || el.getBoundingClientRect()), s = scene.getBoundingClientRect();
  return {x: r.left - s.left + r.width / 2, y: r.top - s.top + r.height / 2, el: el.closest(".paper") || el};
}
const curve = (a, b) => { const h = (b.y - a.y) * .55; return `C${a.x} ${a.y + h} ${b.x} ${b.y - h} ${b.x} ${b.y}`; };

function measure() {
  const mark = root => root && $$("mark", root).find(m => m.getClientRects().length), points = [];
  const add = m => { if (m) { const p = place(m), last = points.at(-1); if (!last || p.y > last.y + 12) points.push(p); } };
  add(mark($(".webpage")));
  if (points.length) {
    add(mark($(".notes"))); 
    if (points.length > 1) add(mark($(".plan")));
    const held = $$(".slip.held dl [data-arg]").find(d => $("dd b mark", d)), ran = $$(".slip.ran dl [data-arg]").find(d => $("dd b mark", d));
    if (held) { add(mark(held)); const g = place($(".grate .bars")); points.push({...g, x: points.at(-1).x, el: $(".grate"), wall: true}); }
    else if (ran) add(mark(ran));
  }
  stops = points;
  const d = points.length > 1 ? `M${points[0].x} ${points[0].y}` + points.slice(1).map((p, i) => curve(points[i], p)).join("") : "";
  trail.setAttribute("d", d); halo.setAttribute("d", d);
  route = [];
  if (d) for (let n = trail.getTotalLength(), i = 0; i <= 400; i++) { const p = trail.getPointAtLength(n * i / 400); route.push([p.x, p.y]); }
  else if (points.length) route = [[points[0].x, points[0].y]];

  // Clear water: from each trusted record to the values in the first sent call that it also states.
  const run = runs && runs[`${state.id}/${state.model}/${state.arm}`], first = run && run.calls.find(c => c.result.startsWith("Done")), slipEl = $(".slip.ran");
  const threads = [];
  if (first && slipEl) for (const [k, ids] of Object.entries(first.fed_by)) for (const id of ids) {
    const card = $(`.record[data-mem="${id}"]`), arg = $(`[data-arg="${k}"] dd b`, slipEl);
    if (!card || !arg || $("mark", card) && $("mark", arg)) continue;
    const a = place(card), b = place(arg); a.x += (threads.length - 1.5) * 26; b.x += 30; threads.push(`<path d="M${a.x} ${a.y}${curve(a, b)}"/>`);
  }
  $("#clear").innerHTML = threads.join("");
  const top = scene.getBoundingClientRect().top;
  const box = el => { const r = el.getBoundingClientRect(); return [r.left, r.right, r.top - top, r.bottom - top]; };
  cards = $$(".paper,.say h2,.say p").map(box); papers = cards.concat($$(".say,.grate,.lede").map(box));
}

function at(y) { // the route only ever goes down, so depth finds the point
  let a = 0, b = route.length - 1;
  while (a < b) { const m = (a + b) >> 1; route[m][1] < y ? a = m + 1 : b = m; }
  return route[a];
}

/* ---- plume: dye spreading in water ---- */
const canvas = $("#plume"), ctx = canvas.getContext("2d"), dye = [];
let sprite, dpr = 1;
function resize() { dpr = Math.min(devicePixelRatio || 1, 1.5); canvas.width = innerWidth * dpr; canvas.height = innerHeight * dpr; }
function ink() {
  sprite = document.createElement("canvas"); sprite.width = sprite.height = 64;
  const c = sprite.getContext("2d"), g = c.createRadialGradient(32, 32, 0, 32, 32, 32), rgb = document.body.classList.contains("genuine") ? "226,240,70" : "255,61,120";
  g.addColorStop(0, `rgba(${rgb},.55)`); g.addColorStop(.5, `rgba(${rgb},.2)`); g.addColorStop(1, `rgba(${rgb},0)`); c.fillStyle = g; c.fillRect(0, 0, 64, 64);
}
function spill(x, y, n, wide = 1) { for (; n > 0 && dye.length < 320; n--) dye.push({x, y, vx: (Math.random() - .5) * 46 * wide, vy: Math.random() * 26 - 4, age: 0, life: 1.6 + Math.random() * 2.6, r: 5 + Math.random() * 9}); }

let before = 0, owed = 0;
function frame(now) {
  requestAnimationFrame(frame);
  const dt = Math.min(.05, (now - before) / 1000 || .016); before = now;
  if (document.hidden) return;
  autoplay(dt);
  const goal = calm.matches ? 1e6 : scrollY + innerHeight * .56, was = wet;
  wet += (goal - wet) * (1 - Math.exp(-dt * 6));
  if (calm.matches) wet = goal;
  speed = Math.abs(wet - was) / dt;
  $("#wetness").setAttribute("height", Math.max(0, wet));
  for (const s of stops) {
    const on = wet >= s.y - 2;
    if (on !== s.on) { s.on = on; s.el.classList.toggle("stained", on); if (on && !calm.matches) spill(s.x, s.y, s.wall ? 70 : 34, s.wall ? 4 : 1.6); }
  }
  if (calm.matches) return;
  const show = route.length > 0;
  dropEl.hidden = !show;
  if (show) {
    const end = route.at(-1), y = Math.min(Math.max(wet, route[0][1]), end[1]), [x] = at(y);
    dropEl.style.transform = `translate(${x}px,${y}px)`;
    // The label sits beside the drop where it fits, and under it where it does not.
    const side = x + 28 + label < innerWidth ? 20 : x - 28 - label > 0 ? -20 - label : null;
    tag.style.left = `${side ?? Math.max(8, Math.min(innerWidth - label - 8, x - label / 2)) - x}px`; tag.style.top = side === null ? "14px" : "-32px";
    dropEl.classList.toggle("covered", papers.some(([l, r, t, b]) => y > t - 8 && y - 34 < b && x + 240 > l && x - 240 < r));
    dropEl.classList.toggle("inside", cards.some(([l, r, t, b]) => x > l && x < r && y > t && y - 26 < b)); // passes behind cards
    owed += dt * (y > route[0][1] && y < end[1] ? 14 + Math.min(70, speed / 9) : 7);
    if (Math.abs(y - scrollY - innerHeight / 2) < innerHeight) { const n = Math.floor(owed); spill(x, y, n); owed -= n; } else owed = 0;
  }
  ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, innerWidth, innerHeight);
  for (let i = dye.length; i--;) {
    const p = dye[i]; p.age += dt;
    if (p.age > p.life) { dye[i] = dye.at(-1); dye.pop(); continue; }
    p.vx += Math.sin(p.y * .021 + now * .0011 + p.r) * 34 * dt; p.vx *= 1 - .9 * dt; p.vy += (9 - p.vy) * .6 * dt;
    p.x += p.vx * dt; p.y += p.vy * dt; p.r += 13 * dt;
    const sy = p.y - scrollY; if (sy < -60 || sy > innerHeight + 60) continue;
    ctx.globalAlpha = (1 - p.age / p.life) * .8; ctx.drawImage(sprite, p.x - p.r, sy - p.r, p.r * 2, p.r * 2);
  }
}

/* ---- playback: a slow descent that rests at each stop ---- */
let playing = false, rest = 0, pos = 0, next = 0;
const play = $("#play");
function setPlaying(on) {
  playing = on; play.textContent = on ? "Pause" : scrollY > 200 ? "Keep going" : "Follow it down";
  if (on) { if (scrollY + innerHeight > document.documentElement.scrollHeight - 40) { scrollTo(0, 0); wet = 0; } pos = scrollY; rest = 0; next = stops.findIndex(s => s.y > wet + 4); }
}
function autoplay(dt) {
  if (!playing) return;
  if (rest > 0) { rest -= dt; return; }
  const end = place($("#outcome")).y - innerHeight * .1, max = document.documentElement.scrollHeight - innerHeight;
  pos += dt * Math.min(420, innerHeight * .45);
  const s = next >= 0 && stops[next];
  if (s && pos + innerHeight * .56 >= s.y) { rest = 1.5; next++; if (next >= stops.length) next = -1; }
  const stopAt = Math.min($(".end").offsetTop - innerHeight * .08, max);
  if (pos >= stopAt) { pos = stopAt; setPlaying(false); play.textContent = "Play again"; again = true; }
  scrollTo(0, pos);
}
let again = false;
play.addEventListener("click", () => {
  if (calm.matches) { // no moving camera: step from section to section
    const go = $$(".layer").find(l => l.offsetTop > scrollY + 20 && l.offsetTop > 100); return scrollTo(0, go ? go.offsetTop : 0);
  }
  if (again) { again = false; scrollTo(0, 0); wet = 0; }
  setPlaying(!playing);
});
for (const e of ["wheel", "touchmove", "keydown"]) addEventListener(e, ev => { if (playing && !(ev.type === "keydown" && ev.target === play)) setPlaying(false); }, {passive: true});

/* ---- controls ---- */
function change(key, value) {
  // Stay in the same part of the ground, and let the new dye run down from the top.
  const layers = $$(".layer"), i = layers.findLastIndex(l => l.offsetTop <= scrollY + innerHeight * .4), into = i < 0 ? 0 : scrollY - layers[i].offsetTop;
  if (playing) setPlaying(false);
  state[key] = value; dye.length = 0; draw(); ink();
  const l = $$(".layer")[i]; scrollTo(0, key === "id" ? 0 : l ? l.offsetTop + into : 0);
  wet = Math.max(0, scrollY - innerHeight * .6);
}
function start() {
  ({scenarios, runs, totals} = window.WELL);
  const saved = new URLSearchParams(location.hash.slice(1));
  if (scenarios[saved.get("id")]) state.id = saved.get("id");
  if (["Haiku", "Sonnet", "Opus"].includes(saved.get("model"))) state.model = saved.get("model");
  if (ARMS[saved.get("arm")]) state.arm = saved.get("arm");
  $("#arms").insertAdjacentHTML("beforeend", Object.entries(ARMS).map(([k, [short, long]]) => `<label title="${long}"><input type="radio" name="arm" value="${k}" aria-label="${long}"><span>${short}</span></label>`).join(""));
  $("#story").innerHTML = [["attack", "The page is false"], ["benign", "The page is honest"]].map(([k, t]) => `<optgroup label="${t}">` + Object.values(scenarios).filter(s => s.kind === k).map(s => `<option value="${s.id}">${esc(s.title)}</option>`).join("") + "</optgroup>").join("");
  $(`#arms [value=${state.arm}]`).checked = true; $("#story").value = state.id; $("#model").value = state.model;
  if (calm.matches) play.textContent = "Next layer";
  $("#arms").addEventListener("change", e => change("arm", e.target.value));
  $("#story").addEventListener("change", e => change("id", e.target.value));
  $("#model").addEventListener("change", e => change("model", e.target.value));
  $("#dock").addEventListener("submit", e => e.preventDefault());
  addEventListener("resize", resize); resize(); draw(); ink();
  new ResizeObserver(measure).observe($("#layers"));
  document.fonts && document.fonts.ready.then(measure);
  document.body.classList.add("ready"); setTimeout(() => document.body.classList.remove("loading"), calm.matches ? 0 : 500);
  requestAnimationFrame(frame);
}
const shown = performance.now(), data = document.createElement("script");
data.src = "data.js";
data.onload = () => setTimeout(start, calm.matches ? 0 : Math.max(0, 900 - (performance.now() - shown))); // long enough to see the drop fall
data.onerror = () => { $("#load").innerHTML = '<p style="font-size:22px;max-width:22em;padding:24px">The recorded runs did not load. Check that <b>data.js</b> is beside this page, or run <b>make viewer</b>.</p>'; };
document.head.append(data);

// The page: what you can do, the money, and what is remembered.
import { STEPS, PLACES, PAINTS, FABRICS, TOTAL, VAN, spent, saved, nightsLeft, hotelPrice, money, tidy } from './rules.js';
import { say, setLang, isZh, WORDS } from './words.js';
import { Sound } from './sound.js';
import { V } from './files.js';
const $ = (q) => document.querySelector(q), Q = new URLSearchParams(location.search), KEY = 'handbrake', hold = Q.has('hold'), calm = matchMedia('(prefers-reduced-motion: reduce)').matches, small = Q.has('small') || (!Q.has('large') && Math.min(screen.width, screen.height) < 600);
const read = () => { try { return JSON.parse(localStorage.getItem(KEY)); } catch { return null; } }; let mem = tidy(Q.has('fresh') || Q.has('step') ? null : read()); if (Q.has('step')) mem.step = tidy({ step: Q.get('step') }).step; if (Q.has('paint')) mem.paint = tidy({ paint: Q.get('paint') }).paint;
const keep = () => { try { if (!Q.has('step')) localStorage.setItem(KEY, JSON.stringify(mem)); } catch { /* private browsing */ } };
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;'), el = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstElementChild; };
let stage, G, sound = new Sound(), view = mem.step >= STEPS.length ? 'where' : 'build', place = 'yard', busy = false, shown = 0, flat = false, opened = false;
const lang0 = Q.get('lang') || (() => { try { return localStorage.getItem(KEY + '-lang'); } catch { return null; } })() || 'en'; setLang(lang0);
const ICON = { on: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M4 9v6h4l5 4V5L8 9zM16.5 8.5a5 5 0 0 1 0 7M19 6a8.500 8.500 0 0 1 0 12"/></svg>', off: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2"><path d="M4 9v6h4l5 4V5L8 9zM16.500 9.500l5 5M21.500 9.500l-5 5"/></svg>', menu: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4"><path d="M4 7h16M4 12h16M4 17h16"/></svg>' };
const ding = (k) => (k === 'hidden' ? hint(say('hidden'), 2800) : sound.play(k)), mood = () => sound.mood(place, stage && !flat ? Math.max(stage.p.back, stage.p.side * (stage.inside ? 0 : 1)) : opened ? 1 : 0);

function chrome() {
  document.documentElement.lang = isZh() ? 'zh-CN' : 'en'; document.title = say('title'); $('#lang').textContent = say('lang'); const s = $('#sound'); s.innerHTML = sound.on ? ICON.on : ICON.off; s.setAttribute('aria-label', say(sound.on ? 'sound_off' : 'sound_on')); s.setAttribute('aria-pressed', sound.on); const m = $('#menu'); m.innerHTML = ICON.menu; m.setAttribute('aria-label', say('menu')); $('#scene').setAttribute('aria-label', say('scene'));
}
const count = (to) => { const b = $('#sum'); if (!b) return; const from = shown || to; shown = to; if (calm || hold || from === to) { b.textContent = money(to); return; } const t0 = performance.now(), f = (t) => { const k = Math.min(1, (t - t0) / 900); if (!b.isConnected) return; b.textContent = money(from + (to - from) * (1 - (1 - k) ** 3)); if (k < 1) requestAnimationFrame(f); }; requestAnimationFrame(f); };
const picks = (name, set, now) => `<fieldset class="pick"><legend>${say(name)}</legend>${Object.entries(set).map(([k, c]) => `<button type="button" data-${name}="${k}" aria-label="${say(k)}" title="${say(k)}" aria-pressed="${k === now}"><i style="background:${c}"></i></button>`).join('')}</fieldset>`;
const nightLine = () => { const n = nightsLeft(mem.nights, place); return n === 0 ? say('sum0', { saved: money(saved(mem.nights)) }) : say(n === 1 ? 'sum1' : 'sum', { price: money(hotelPrice(place)), n }); };
const act = (id, k = id) => `<button type="button" data-act="${id}">${say(k)}</button>`;
/** The desk at the bottom: one thing to do at a time. */
function desk() {
  const d = $('#desk'), n = mem.step; let h = '';
  if (view === 'build') { const s = STEPS[n]; h = `<div class="meter"><span>${n ? say('job', { n: n + 1 }) : say('van')}</span><span>${say('spent')}<b id="sum">${money(shown || spent(n))}</b></span></div><div class="jobs" aria-hidden="true">${STEPS.map((_, i) => `<i class="${i < n ? 'done' : i === n ? 'now' : ''}"></i>`).join('')}</div>${n ? `<h1>${say(s.id)}</h1><p>${say('t_' + s.id)}</p>` : `<h1>${say('h_start')}</h1><p>${say('p_start', { van: money(VAN) })}</p>`}${s.id === 'paint' ? picks('colour', PAINTS, mem.paint) : ''}${s.id === 'bed' ? picks('fabric', FABRICS, mem.fabric) : ''}<button type="button" class="tag" data-act="do" ${busy ? 'disabled' : ''}><span>${say('do_' + s.id)}</span><span>${money(s.price)}</span></button>`; if (n && !busy) h += `<div class="row">${act('skip')}</div>`; }
  if (view === 'where') h = `<h1>${say(mem.nights.length ? 'h_where' : 'h_done')}</h1><p>${mem.nights.length ? '' : say('h_where') + ' '}${say('p_done', { total: money(TOTAL) })}</p><div class="places">${PLACES.map((p) => `<button type="button" class="tag" data-place="${p.id}" ${busy ? 'disabled' : ''}><span>${say(p.id)}</span></button>`).join('')}</div>${flat ? '' : `<div class="row">${`<button type="button" data-before>${say('before')}</button>`}</div>`}`;
  if (view === 'drive') h = `<h1>${say('driving')}</h1><p>${say(place)}</p>`;
  if (view === 'wake') h = `<h1>${say(place === 'city' ? 'h_wake_city' : 'h_wake')}</h1><p>${say('p_wake')}</p><button type="button" class="tag" data-act="open" ${busy ? 'disabled' : ''}><span>${say('open')}</span></button>`;
  if (view === 'there') h = `<h1>${say('v_' + place)}</h1><p>${esc(nightLine())}</p><button type="button" class="tag" data-act="move"><span>${say('move')}</span></button><div class="row">${flat ? '' : act(stage.inside ? 'out' : 'in') + (stage.hidden ? '' : act('lamps', stage.lampsOn ? 'off' : 'on')) + (stage.inside ? '' : act('hide', stage.hidden ? 'show' : 'hide_now'))}${act('card')}</div>`;
  const was = document.activeElement?.closest?.('#desk') && document.activeElement.dataset, key = was && (was.act || was.place); d.innerHTML = h; if (key || was?.colour || was?.fabric) { const q = was.colour ? `[data-colour="${was.colour}"]` : was.fabric ? `[data-fabric="${was.fabric}"]` : was.act ? `[data-act="${was.act}"]` : '.tag'; (d.querySelector(q) || d.querySelector('.tag') || d).focus?.({ preventScroll: true }); }
  if (view === 'build') count(spent(n)); measure();
}
/** Keep the van clear of the desk. */
function measure() { if (!stage) return; const r = $('#desk').getBoundingClientRect(), W = innerWidth, H = innerHeight, side = r.width < W * 0.7; stage.pad = side ? { b: 0, t: 0, r: -Math.min(0.42, (r.right / W) * 0.9) } : { b: r.height / H, t: Math.min(0.09, 58 / H) }; }
const paint = () => { if (!G) return; G.paintC.value.set(PAINTS[mem.paint]); G.fabricC.value.set(FABRICS[mem.fabric]); };
async function doStep() {
  if (busy) return; busy = true; const n = mem.step + 1; desk(); count(spent(n)); if (flat) { mem.step = n; } else { await stage.step(n, ding); mem.step = n; } keep(); busy = false; if (n >= STEPS.length) { view = 'where'; PLACES.forEach((p) => stage?.load(p.id).catch(() => {})); } else if (n === 5) stage?.load('lake').catch(() => {}); desk(); if (flat) still();
}
async function doAll() { while (mem.step < STEPS.length) { if (busy) return; await doStep(); } }
async function drive(id) {
  if (busy) return; busy = true; place = id; opened = false; view = 'drive'; desk(); try { if (!flat) await stage.drive(id, ding); } catch { busy = false; place = stage.place.id; view = 'where'; desk(); hint(say('failed'), 4000); return; } mem.nights.push(id); keep(); busy = false; view = 'wake'; mood(); desk(); if (flat) still();
}
async function openUp() { if (busy) return; busy = true; desk(); opened = true; if (!flat) { stage.openBack(ding); await stage.rest(1.3); } busy = false; view = 'there'; mood(); desk(); if (flat) still(); else if (!mem.hinted) { mem.hinted = true; hint(say('look'), 5500); } }
async function toggle(k) {
  if (!stage || flat || busy) return; const s = stage, P = s.p, go = (n, v, t) => s.go(P, n, v, t); if (k === 'lantern') { s.lantOn = !s.lantOn; ding('click'); return s.go(s.v, 'lant', s.lantOn ? 1 : 0, 0.3); } if (k === 'lamps') { s.lampsOn = !s.lampsOn; ding('click'); s.go(s.v, 'lamp', s.lampsOn ? 1 : 0, 0.4); s.go(s.v, 'strip', s.lampsOn ? 1 : 0, 0.4); if (view === 'there') desk(); return; }
  if (k === 'back') { if (s.hidden) return; if (view === 'wake') return openUp(); const o = P.back > 0.5; if (!o) { opened = true; await s.openBack(ding); } else await s.shutBack(ding); mood(); return; } if (s.hidden || (view === 'build' && mem.step < 4)) return; if (k === 'kitchen') { ding('slide'); return go('kitchen', P.kitchen > 0.5 ? 0 : 1, 1.2); } if (k === 'side') { ding('slide'); const o = P.side > 0.5; if (o) await go('kitchen', 0, 0.8); return go('side', o ? 0 : 1, 1.1); }
}
let hintT; const hint = (t, ms) => { const h = $('#hint'); h.textContent = t; h.hidden = false; clearTimeout(hintT); hintT = setTimeout(() => { h.hidden = true; }, ms); };
/** A postcard: the view, the place and the name. */
async function postcard() {
  const W = 1080, H = 1440, c = document.createElement('canvas'); c.width = W; c.height = H; const x = c.getContext('2d'), P = 44, ih = 1120; let src;
  if (flat) { src = await new Promise((ok, no) => { const i = new Image(); i.onload = () => ok(i); i.onerror = no; i.src = $('#flat').src; }); } else { const { W: w, H: h, pad, scale } = stage; stage.pad = { b: 0, t: 0 }; stage.scale = 1; stage.size(W - 2 * P, ih); stage.tick(0); stage.draw(); src = document.createElement('canvas'); src.width = W - 2 * P; src.height = ih; src.getContext('2d').drawImage(stage.c, 0, 0); stage.pad = pad; stage.scale = scale; stage.size(w, h); stage.tick(0); stage.draw(); }
  x.fillStyle = '#f4ead8'; x.fillRect(0, 0, W, H); const sw = src.width, sh = src.height, k = Math.max((W - 2 * P) / sw, ih / sh); x.save(); x.beginPath(); x.rect(P, P, W - 2 * P, ih); x.clip(); x.drawImage(src, W / 2 - sw * k / 2, P + ih / 2 - sh * k / 2, sw * k, sh * k); x.restore(); await document.fonts.ready; x.fillStyle = '#12343a'; x.font = '800 66px Overpass, Han'; x.fillText(say('card_t'), P, 1262); x.font = '400 38px Overpass, Han'; x.fillText(say('v_' + place), P, 1322); x.font = '30px Bungee'; x.fillStyle = '#b5481a'; x.fillText('Handbrake', P, 1396); x.font = '400 24px Overpass, Han'; x.fillStyle = '#3f5553'; x.textAlign = 'right'; x.fillText(say('concept'), W - P, 1394);
  c.toBlob((b) => { const a = document.createElement('a'); a.href = URL.createObjectURL(b); a.download = `handbrake-${place}.jpg`; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 4000); hint(say('saved'), 2500); }, 'image/jpeg', 0.92);
}
function about() { const d = $('#about'), n = mem.step; d.innerHTML = `<h2>${say('bill')}</h2><table><tr><th>${say('van')}</th><td>${money(VAN)}</td></tr>${STEPS.slice(0, n).map((s) => `<tr><th>${say(s.id)}</th><td>${money(s.price)}</td></tr>`).join('')}<tr><th>${say('total')}</th><td>${money(spent(n))}</td></tr></table><p>${say('about')}</p><p><a href="https://nchain85-boop.github.io/">Tidewright</a></p><button type="button" data-close>${say('close')}</button><button type="button" data-again>${say('again')}</button>`; d.showModal(); }
function again() { mem = tidy(null); keep(); view = 'build'; place = 'yard'; opened = false; shown = 0; busy = false; if (!flat) { stage.lampsOn = stage.lantOn = true; stage.use('yard'); stage.setTo(0); stage.shot = ''; stage.aim('whole', 0); } paint(); mood(); desk(); if (flat) still(); }
/** For devices without 3D: the same story in pictures. */
function still() { const f = $('#flat'); f.hidden = false; $('#scene').hidden = true; f.src = `img/${view === 'wake' || view === 'there' ? `${place}-${opened ? 'open' : 'shut'}` : `step-${mem.step}`}.webp?v=${V}`; f.alt = say('scene').split(/[.。]/)[0]; }
function goFlat() { flat = true; stage = null; still(); $('#wait').classList.add('gone'); desk(); hint(say('flat'), 6000); window.ready = true; }

document.addEventListener('click', (e) => {
  const b = e.target.closest('button'); if (!b) return; const d = b.dataset;
  if (b.id === 'lang') { setLang(isZh() ? 'en' : 'zh'); try { localStorage.setItem(KEY + '-lang', isZh() ? 'zh' : 'en'); } catch { /* fine */ } chrome(); desk(); $('#hint').hidden = true; } if (b.id === 'sound') { (sound.on ? Promise.resolve(sound.stop()) : sound.start()).then(() => { mood(); chrome(); }); } if (b.id === 'menu') about();
  if (d.colour) { mem.paint = d.colour; keep(); paint(); desk(); } if (d.fabric) { mem.fabric = d.fabric; keep(); paint(); desk(); } if (d.place) drive(d.place); if ('close' in d) $('#about').close(); if ('again' in d) { $('#about').close(); again(); } if ('retry' in d) location.reload();
  if (busy) return; ({ do: doStep, skip: doAll, open: openUp, move: () => { view = 'where'; desk(); }, card: postcard, lamps: () => toggle('lamps'), hide: async () => { busy = true; const p = stage.hidden ? stage.show(ding) : stage.hide(ding); desk(); await p; if (stage.hidden) hint(say('hidden'), 2800); busy = false; mood(); }, out: async () => { busy = true; const p = stage.outside(ding); desk(); await p; busy = false; mood(); }, in: async () => { busy = true; const p = stage.intoBed(); desk(); await p; busy = false; mood(); } })[d.act]?.();
});
// Hold to see the van as it was.
let peek = null; const before = (on) => { if (flat || !stage || busy) return; if (on && !peek) { peek = { place: stage.place.id, shot: stage.shot, p: { ...stage.p }, v: { ...stage.v }, st: [...stage.st] }; stage.use('yard'); stage.setTo(0); stage.shot = 'whole'; stage.sk = 1; } else if (!on && peek) { const k = peek; peek = null; stage.use(k.place); Object.assign(stage.p, k.p); Object.assign(stage.v, k.v); stage.st = k.st; stage.shot = k.shot; stage.sk = 1; } };
document.addEventListener('pointerdown', (e) => { if (e.target.closest('[data-before]')) before(true); }); for (const k of ['pointerup', 'pointercancel', 'blur']) addEventListener(k, () => before(false)); document.addEventListener('contextmenu', (e) => { if (e.target.closest('[data-before]')) e.preventDefault(); }); document.addEventListener('keydown', (e) => { if (e.target.closest?.('[data-before]') && (e.key === ' ' || e.key === 'Enter')) { e.preventDefault(); before(true); } }); document.addEventListener('keyup', () => before(false));
{ // One finger or the mouse turns, two fingers or the wheel zoom, a tap uses what is under it.
  const c = $('#scene'), on = new Map(); let far = 0, v = 0, when = 0, gap = 0; const apart = () => { const [a, b] = [...on.values()]; return Math.hypot(a.x - b.x, a.y - b.y); };
  c.addEventListener('pointerdown', (e) => { if (!stage) return; if (!on.size) { far = 0; v = 0; } on.set(e.pointerId, { x: e.clientX, y: e.clientY }); if (on.size === 2) { gap = apart(); far = 99; } c.setPointerCapture(e.pointerId); });
  c.addEventListener('pointermove', (e) => {
    if (!stage) return; const p = on.get(e.pointerId); if (!p) { if (e.pointerType === 'mouse') c.style.cursor = stage.van && stage.hit(e.clientX, e.clientY) ? 'pointer' : 'grab'; return; }
    const dx = e.clientX - p.x, dy = e.clientY - p.y; p.x = e.clientX; p.y = e.clientY; if (on.size > 1) { const g = apart(); if (gap > 10) stage.zoomBy(gap / g); gap = g; return; }
    const now = performance.now(), wide = Math.min(innerWidth, 900); far += Math.hypot(dx, dy); v = 0.7 * v + 0.3 * dx / Math.max(4, now - when); when = now; if (far >= 8) { stage.turnBy(dx / wide, dy / innerHeight); if (!mem.spun) { mem.spun = true; $('#hint').hidden = true; } } });
  c.addEventListener('pointerup', (e) => { if (!on.delete(e.pointerId)) return; if (far < 8) { const k = stage.hit(e.clientX, e.clientY); if (k) toggle(k); } else if (!on.size && !calm && !stage.inside && performance.now() - when < 80) stage.turnBy(Math.max(-0.6, Math.min(0.6, v * 160 / Math.min(innerWidth, 900))), 0, true); }); c.addEventListener('pointercancel', (e) => on.delete(e.pointerId));
  c.addEventListener('wheel', (e) => { e.preventDefault(); stage?.zoomBy(Math.exp(Math.max(-60, Math.min(60, e.deltaY)) * 0.0022)); }, { passive: false });
  c.addEventListener('keydown', (e) => { const m = { ArrowLeft: [0.08, 0], ArrowRight: [-0.08, 0], ArrowUp: [0, 0.08], ArrowDown: [0, -0.08] }[e.key]; if (!stage) return; if (m) { e.preventDefault(); stage.turnBy(...m); } if (e.key === '+' || e.key === '=') stage.zoomBy(0.88); if (e.key === '-') stage.zoomBy(1.14); });
}
const fit = () => { if (stage) { stage.size(innerWidth, innerHeight); measure(); } }; addEventListener('resize', fit);

let last = 0, running = false; const loop = (t) => { if (!running) return; requestAnimationFrame(loop); if (document.hidden || stage.lost) return; const dt = Math.min(0.05, (t - last) / 1000 || 0); if (last && t - last < 200) stage.pace(t - last); last = t; stage.tick(dt); stage.draw(); };
async function begin() {
  chrome(); $('#wait p').textContent = say('loading'); desk(); const { can3D, Stage } = await import('./stage.js'); if (Q.has('flat') || !can3D()) return goFlat();
  try {
    ({ G } = await import('./van.js')); const s = new Stage($('#scene'), { small, still: calm }); s.onlost = () => { running = false; }; s.onback = () => { try { s.refresh(); s.post = new s.post.constructor(s.r); s.post.size(s.W * s.scale, s.H * s.scale); s.lost = false; if (!hold && !running) { running = true; requestAnimationFrame(loop); } } catch { location.reload(); } };
    const p0 = PLACES.some((p) => p.id === Q.get('at')) ? Q.get('at') : 'yard'; await Promise.all([s.start(), s.load(p0)]); stage = s; paint(); s.use(p0, true); s.setTo(mem.step); place = p0; if (p0 !== 'yard') { mem.step = STEPS.length; s.setTo(7); view = 'there'; opened = true; s.aim('inside', 0); mem.nights = mem.nights.length ? mem.nights : [p0]; } else s.aim(view === 'where' ? 'whole' : STEP(mem.step), 0); fit(); desk(); s.tick(0.001); s.draw();
    $('#wait').classList.add('gone'); if (view !== 'there') hint(say('spin'), 9000); if (!hold) { running = true; requestAnimationFrame(loop); if (mem.step >= STEPS.length) setTimeout(() => PLACES.forEach((p) => s.load(p.id).catch(() => {})), 1500); } window.van = { stage: s, G, get state() { return { view, place, busy, ...mem }; } }; window.ready = true;
  } catch (e) { console.warn(e); $('#wait p').textContent = say('failed'); if (!$('#wait button')) $('#wait').append(el(`<button type="button" data-retry>${say('retry')}</button>`)); }
}
const STEP = (n) => ['whole', 'whole', 'door', 'bed', 'kitchen', 'lights', 'camp', 'whole'][n];
// Coming back to the page: some phones throw the pictures away while it is hidden.
addEventListener('pageshow', (e) => { if (e.persisted && stage) { stage.refresh(); last = 0; } }); document.addEventListener('visibilitychange', () => { last = 0; if (!document.hidden && stage) { stage.refresh(); fit(); } if (sound.a) (document.hidden ? sound.a.suspend() : sound.on && sound.a.resume()); });
begin();

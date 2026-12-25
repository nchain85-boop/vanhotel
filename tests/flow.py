"""Walks the whole visit in a real browser, at phone and desktop size, in both languages.
python3 tests/flow.py [SITE] [OUT] [case ...]   The clock is held and stepped by hand, so it is quick without a graphics card."""
import sys, io, pathlib, threading, functools, http.server, glob, time
from playwright.sync_api import sync_playwright
SITE = sys.argv[1] if len(sys.argv) > 1 else str(pathlib.Path(__file__).parent.parent); OUT = pathlib.Path(sys.argv[2] if len(sys.argv) > 2 else '/tmp/flow'); OUT.mkdir(exist_ok=True)
CASES = {'phone': (390, 844, 'en'), 'phonezh': (390, 844, 'zh'), 'desk': (1280, 800, 'en'), 'deskzh': (1280, 800, 'zh'), 'small': (360, 640, 'en'), 'wide': (844, 390, 'zh')}
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
Q.extensions_map = {**Q.extensions_map, '.js': 'text/javascript', '.webp': 'image/webp', '.woff2': 'font/woff2'}
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start(); URL = f'http://127.0.0.1:{srv.server_port}/'
# Anything cut off, overlapping, too small to tap or too faint to read.
AUDIT = '''() => { const bad = [], vis = (e) => { const r = e.getBoundingClientRect(), s = getComputedStyle(e); return r.width && r.height && s.visibility !== 'hidden' && !e.closest('[hidden]') && !(e.closest('dialog') && !e.closest('dialog').open); };
 if (document.documentElement.scrollWidth > innerWidth) bad.push('sideways scroll');
 for (const b of document.querySelectorAll('button, a')) { if (!vis(b)) continue; const r = b.getBoundingClientRect(); if (b.tagName === 'BUTTON' && (r.width < (b.closest('.kit .pick') ? 36 : 43.5) || r.height < 43.5)) bad.push(`small ${b.id || b.textContent} ${r.width | 0}x${r.height | 0}`); if (r.left < -1 || r.right > innerWidth + 1 || r.top < -1 || r.bottom > innerHeight + 1) bad.push(`off screen ${b.id || b.textContent}`); if (b.scrollWidth > b.clientWidth + 1) bad.push(`cut off ${b.textContent}`); if (!(b.textContent.trim() || b.getAttribute('aria-label'))) bad.push('no name'); }
 const d = document.querySelector('#desk').getBoundingClientRect(), t = document.querySelector('#top nav').getBoundingClientRect(); if (d.top < t.bottom && d.right > t.left) bad.push('desk under the top bar'); if (d.height > innerHeight * 0.62 && innerWidth < innerHeight) bad.push(`desk tall ${d.height | 0}`);
 const h = document.querySelector('#hint'); if (vis(h)) { const r = h.getBoundingClientRect(); for (const q of ['#brand', '#top nav', '#desk', '#tuck']) { const o = document.querySelector(q).getBoundingClientRect(); if (r.left < o.right && r.right > o.left && r.top < o.bottom && r.bottom > o.top) bad.push('hint over ' + q); } }
 if (/undefined|NaN|\\{/.test(document.body.innerText)) bad.push('broken words'); return bad; }'''
RUN = '''async ([secs, dt]) => { const s = van.stage; for (let t = 0; t < secs; t += dt) { s.tick(dt); await new Promise((r) => setTimeout(r)); } s.draw(); }'''
fails = []
def main(p, name):
    w, h, lang = CASES[name]; exe = (glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome') + [None])[0]
    b = p.chromium.launch(executable_path=exe, args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); c = b.new_context(viewport={'width': w, 'height': h}, accept_downloads=True); g = c.new_page()
    def note(m): fails.append(f'{name}: {m}'); print('FAIL', name, m, flush=True)
    g.on('console', lambda m: note(m.text[:300]) if m.type in ('error', 'warning') and 'GPU stall' not in m.text else None); g.on('pageerror', lambda e: note(str(e))); g.on('response', lambda r: note(f'{r.status} {r.url}') if r.status >= 400 else None)
    run = lambda s, dt=.05: g.evaluate(RUN, [s, dt])
    def shot(k): g.screenshot(path=OUT / f'{name}-{k}.jpg', type='jpeg', quality=88); [note(f'{k}: {x}') for x in g.evaluate(AUDIT)]
    def state(): return g.evaluate('van.state')
    def check(ok, m): ok or note(m)
    g.goto(URL + f'?hold&lang={lang}'); g.wait_for_function('window.ready', timeout=60000); g.wait_for_timeout(750); shot('0-start')
    full = name in ('phone', 'desk')
    g.click('[data-colour=pine]' if full else '[data-colour=tangerine]')
    for n in range(1, 8):
        if n == 3 and full: g.click('[data-fabric=rust]')
        g.click('[data-act=do]')
        if full: run(1.6); shot(f'{n}-mid')
        if n == 7: run(6.5, .1); shot('7-hidden')
        for _ in range(9):
            run(2, .1)
            if not state()['busy']: break
        check(state()['step'] == n and not state()['busy'], f'step {n} did not finish: {state()}'); g.wait_for_timeout(20)
        if full or n in (4, 6): shot(f'{n}-done')
    check(state()['view'] == 'where', 'no choice of place'); shot('8-where')
    # the panel tucked away and back, then every shape, colour and part
    g.click('#tuck'); g.wait_for_timeout(450); run(1, .1); check(g.evaluate("document.querySelector('#desk').inert && getComputedStyle(document.querySelector('#desk')).visibility === 'hidden'"), 'panel not tucked'); shot('8-tucked'); g.click('#tuck'); g.wait_for_timeout(450); run(1, .1)
    g.click('[data-act=yours]'); run(1.5, .1); shot('k-shape'); g.click('[data-to=boxy]'); g.click('[data-to=high]'); run(2.5, .1); shot('k-boxyhigh'); check(g.evaluate('van.G.form.value.x === 1 && van.G.form.value.y === 1'), 'shape did not change')
    for tab, pick in (('colour', ['[data-colour=slate]', '[data-top=charcoal]', '[data-top=match]', '[data-top=cream]', '[data-fabric=bottle]']), ('wheels', ['[data-to=whitewall]', '[data-to=mag]', '[data-to=chunky]']), ('load', ['[data-to=canoe]', '[data-to=none]', '[data-to=boards]'])):
        g.click(f'[data-tab={tab}]'); [g.click(q) for q in pick]; run(1.5, .1); shot(f'k-{tab}')
    k = state(); check((k['body'], k['roof'], k['wheels'], k['load'], k['paint'], k['top'], k['fabric']) == ('boxy', 'high', 'chunky', 'boards', 'slate', 'cream', 'bottle'), f'choices: {k}'); g.click('[data-act=done]'); run(1.5, .1); shot('k-done')
    # all the way round, from above, and closer
    g.mouse.move(w * .55, h * .3)
    for k in range(4 if full else 2):
        g.mouse.down(); g.mouse.move(w * .55 + min(w, 900) * .22, h * .3, steps=4); g.mouse.move(w * .55 + min(w, 900) * .436, h * .3, steps=4); g.wait_for_timeout(120); g.mouse.up(); run(1.5, .1); shot(f'8-round{k}'); g.mouse.move(w * .55, h * .3)
    yaw = g.evaluate('van.stage.orb.x'); check(abs(yaw - 1.57 * (4 if full else 2)) < .5, f'did not turn as far as the finger: {yaw}')
    g.mouse.down(); g.mouse.move(w * .55, h * .3 + h * .35, steps=5); g.mouse.up(); g.mouse.wheel(0, 300); run(1.5, .1); shot('8-above'); g.mouse.wheel(0, -900)
    if full:
        r = g.locator('[data-before]').bounding_box(); g.mouse.move(r['x'] + 20, r['y'] + 20); g.mouse.down(); run(.2); shot('8-before'); g.mouse.up(); run(.2); check(g.evaluate('van.stage.st[7]') == 1, 'before did not let go')
    for place in (('lake', 'snow', 'city') if full else ('lake',)):
        g.click(f'[data-place={place}]'); run(1); g.wait_for_function(f'van.stage.ready("{place}")', timeout=30000); run(5, .1); check(state()['view'] == 'wake', f'not awake at {place}: {state()}'); shot(f'9-{place}-dark')
        g.click('[data-act=open]'); run(6, .1); check(state()['view'] == 'there', 'doors did not open'); shot(f'9-{place}-open')
        g.click('[data-act=out]'); run(5, .1); g.wait_for_timeout(20); g.evaluate("document.querySelector('#hint').hidden = true"); shot(f'9-{place}-out')
        g.click('[data-act=lamps]'); run(1); g.click('[data-act=lamps]'); run(1); g.click('[data-act=hide]'); run(6, .1); check(g.evaluate('van.stage.hidden && van.stage.v.hide === 1 && van.stage.p.side === 0'), 'not hidden'); shot(f'9-{place}-hidden')
        if place != 'snow': g.click('[data-act=hide]'); run(6, .1); check(g.evaluate('!van.stage.hidden && van.stage.p.side === 1'), 'not opened up')
        g.click('[data-act=in]'); run(2, .1); check(g.evaluate('van.stage.inside && van.stage.v.hide === 0 && van.stage.v.lamp === 1'), 'not back in bed')
        if place == 'lake':
            with g.expect_download(timeout=20000) as d: g.click('[data-act=card]')
            d.value.save_as(OUT / f'{name}-card.jpg'); run(.2)
        g.click('[data-act=move]')
    n = len(state()['nights']); check(n == (3 if full else 1), 'nights not counted'); g.click('#menu'); shot('a-bill'); g.click('[data-close]'); g.click('#sound'); g.wait_for_timeout(150); check(g.get_attribute('#sound', 'aria-pressed') == 'true', 'sound')
    # Leave and come back, and lose the graphics card for a moment.
    g.goto('about:blank'); g.go_back(); g.wait_for_function('window.ready', timeout=60000); check(state()['step'] == 7 and len(state()['nights']) == n and state()['body'] == 'boxy' and g.evaluate('van.G.form.value.y === 0 || van.stage.v.high === 1'), 'visit forgotten'); run(.3)
    if full:
        g.evaluate("window.gl = document.querySelector('#scene').getContext('webgl2').getExtension('WEBGL_lose_context'); gl.loseContext()"); g.wait_for_timeout(200); g.evaluate('gl.restoreContext()'); g.wait_for_timeout(400); run(.3); shot('b-back')
        g.click('#menu'); g.click('[data-again]'); run(.3); check(state()['step'] == 0, 'start again'); g.click('[data-act=do]'); run(8, .1); g.click('[data-act=skip]'); [run(4, .1) for _ in range(12)]; check(state()['step'] == 7, f'finish all: {state()}')
        g.goto(URL + f'?flat&fresh&lang={lang}'); g.wait_for_function('window.ready'); g.wait_for_timeout(300); shot('c-flat'); g.click('[data-act=do]'); g.click('[data-act=skip]'); g.click('[data-place=lake]'); g.click('[data-act=open]'); g.wait_for_timeout(300); shot('c-flat-end')
    b.close(); print(name, 'done', flush=True)
t0 = time.time()
with sync_playwright() as p:
    for n in (sys.argv[3:] or CASES): main(p, n)
print(f'{len(fails)} problems, {time.time() - t0:.0f} s'); sys.exit(bool(fails))

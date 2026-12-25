"""Draws img/ (for devices without 3D), share.jpg and touch.png from the site itself: python3 tools/stills.py [SITE]"""
import sys, io, base64, glob, pathlib, threading, functools, http.server
from PIL import Image
from playwright.sync_api import sync_playwright
R = pathlib.Path(__file__).parent.parent; SITE = sys.argv[1] if len(sys.argv) > 1 else str(R)
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(s, *a): pass
Q.extensions_map = {**Q.extensions_map, '.js': 'text/javascript'}
srv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Q, directory=SITE)); threading.Thread(target=srv.serve_forever, daemon=True).start()
DRAW = '''async ([place, n, shot, open, w, h, pad]) => { const s = van.stage; await s.load(place); s.use(place, true); s.setTo(n); if (place !== 'yard') { s.p.back = open; if (shot === 'inside') s.p.side = s.p.kitchen = 0; } s.shot = shot; s.sk = 1; s.pad = pad; s.scale = 1; s.expo = 0; s.size(w, h); s.tick(.001); s.draw(); return s.c.toDataURL('image/png'); }'''
P = {'b': .1, 't': .12}
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=glob.glob('/opt/pw-browsers/chromium-*/chrome-linux*/chrome')[0], args=['--use-angle=swiftshader', '--enable-unsafe-swiftshader', '--ignore-gpu-blocklist']); g = b.new_page(viewport={'width': 900, 'height': 700}); g.goto(f'http://127.0.0.1:{srv.server_port}/?hold&large'); g.wait_for_function('window.ready', timeout=60000)
    draw = lambda *a: Image.open(io.BytesIO(base64.b64decode(g.evaluate(DRAW, list(a)).split(',')[1]))).convert('RGB'); save = lambda im, f: im.save(R / 'img' / f, quality=82, method=6); (R / 'img').mkdir(exist_ok=True)
    for n, s in enumerate(['whole', 'whole', 'door', 'bed', 'kitchen', 'lights', 'welcome', 'whole']): save(draw('yard', n, s, 1, 1200, 1000, P), f'step-{n}.webp')
    for q in ('lake', 'snow', 'city'): save(draw(q, 7, 'inside', 0, 1200, 1000, {'b': 0, 't': 0}), f'{q}-shut.webp'); save(draw(q, 7, 'inside', 1, 1200, 1000, {'b': 0, 't': 0}), f'{q}-open.webp')
    draw('lake', 7, 'inside', 1, 1200, 630, {'b': 0, 't': 0}).save(R / 'share.jpg', quality=88)
    g.set_viewport_size({'width': 180, 'height': 180}); g.goto('about:blank'); g.set_content('<body style="margin:0;background:#12343a;padding:18px">' + (R / 'icon.svg').read_text().replace('<svg ', '<svg width="144" height="144" ')); g.screenshot(path=R / 'touch.png'); b.close()

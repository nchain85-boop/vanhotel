"""Run before every push: python3 tools/stamp.py
Gives every file an address that changes when anything changes, so nobody is left with a mixture of old and new."""
import hashlib, json, pathlib, re
R = pathlib.Path(__file__).parent.parent; h = hashlib.sha256()
for d in ('css', 'data', 'fonts', 'img', 'js', 'light', 'tex', 'vendor', 'view'):
    for f in sorted((R / d).rglob('*')):
        if f.is_file() and f.name != 'files.js': h.update(f.read_bytes())
v = h.hexdigest()[:8]; f = R / 'js/files.js'; f.write_text(re.sub(r"V = '\w+'", f"V = '{v}'", f.read_text()))
m = json.dumps({'imports': {f'./{p.relative_to(R).as_posix()}': f'./{p.relative_to(R).as_posix()}?v={v}' for p in [*sorted((R / 'js').glob('*.js')), R / 'vendor/three.js']}}); p = R / 'index.html'; s = p.read_text()
s = re.sub(r'<script type="importmap">.*?</script>\n', '', s); s = re.sub(r'(css/app\.css|js/app\.js)(\?v=\w+)?"', rf'\1?v={v}"', s); s = s.replace('<script type="module"', f'<script type="importmap">{m}</script>\n<script type="module"', 1); p.write_text(s); print(v)

"""Rebuilds fonts/. Needs fonttools and brotli. SRC holds Overpass.ttf, Bungee-Regular.ttf and NotoSansSC.ttf from Google Fonts.
Run it after adding Chinese wording:  python3 tools/fonts.py SRC"""
import sys, pathlib, re
from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
SRC = pathlib.Path(sys.argv[1]); root = pathlib.Path(__file__).parent.parent; out = root / 'fonts'
LAT = ''.join(chr(c) for c in [*range(32, 127), 0xa5, 0x2013, 0x2018, 0x2019, 0x201c, 0x201d, 0x2026])
words = (root / 'js/words.js').read_text('utf8'); han = ''.join(sorted(set(re.findall(r'[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]', words))))
def make(f, chars, to): o = subset.Options(); o.flavor = 'woff2'; o.layout_features = ['kern', 'liga', 'mark', 'ccmp', 'tnum']; s = subset.Subsetter(o); s.populate(text=chars); s.subset(f); f.flavor = 'woff2'; f.save(out / to); print(to, (out / to).stat().st_size)
make(TTFont(SRC / 'Overpass.ttf'), LAT, 'overpass.woff2'); make(TTFont(SRC / 'Bungee-Regular.ttf'), LAT, 'bungee.woff2')
for w, to in ((400, 'han.woff2'), (800, 'han-bold.woff2')):
    f = TTFont(SRC / 'NotoSansSC.ttf'); s = subset.Subsetter(subset.Options()); s.populate(text=han); s.subset(f); make(instancer.instantiateVariableFont(f, {'wght': w}), han, to)

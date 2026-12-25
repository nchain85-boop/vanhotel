# Handbrake

A rusty van becomes a room you can park anywhere, in seven jobs and on a small budget. From outside it still looks like an old van. Drag to walk all the way round it. Then you choose where to wake up, drive there, and open the back doors on a lake at sunrise, mountains in the snow or a city at night.

A concept by Tidewright. The van, the places and the prices are invented, and nothing is for sale.

Live: https://nchain85-boop.github.io/vanhotel/

## Look at it on your own computer

    python3 -m http.server 8000

Then open http://localhost:8000. There is nothing to build.

| Add to the address | What it does |
| --- | --- |
| `?fresh` | Starts from the beginning and ignores the saved visit |
| `?step=5` | Starts with that many jobs done, 0 to 7 |
| `?at=snow` | Starts in bed with the doors open: `lake`, `snow` or `city` |
| `&paint=pine` | Van colour: `tangerine`, `pine`, `sky`, `butter` |
| `&lang=zh` | Chinese |
| `&hold` | Holds the clock. `van.stage.tick(1/30); van.stage.draw()` steps it, for filming |
| `&small` or `&large` | The lighter pictures phones get, or the full ones |
| `&flat` | The version for devices without 3D |

## What is where

- `js/rules.js` prices and sums. `js/words.js` every sentence, English beside Chinese.
- `js/app.js` the page. `js/stage.js` the camera and everything that moves. `js/van.js`, `backdrop.js`, `post.js` the drawing. `js/sound.js` the sounds, made in the browser.
- `data/`, `light/`, `view/`, `tex/` what Blender made. `img/` the pictures for devices without 3D.
- `blender/` how it was made.

## Checks

    npm test                      # the sums and the words
    python3 tests/flow.py         # the whole visit, in a browser, at six sizes

Before every push: `python3 tools/stamp.py`. After changing Chinese wording: `python3 tools/fonts.py FOLDER_WITH_THE_FONTS`.

## Changing the van or the places

Needs Python with `bpy`, `numpy`, `scipy`, `scikit-image`, `pillow`, `openexr` and `oidn`.

    cd blender
    python3 plates.py lake OUT in 32 32       # the view from the bed. Also: orbit 14 20 (all the way round), pano 4 40. Places: lake snow city yard
    python3 bake.py BAKES 1024 40             # the light on the van, in every place. Set PANO to the folder holding the pano pictures
    python3 pack.py OUT BAKES ..              # small files for the page
    cd .. && python3 tools/stills.py && python3 tools/stamp.py

## Make it yours

The body shapes are one model. `warp()` in `js/van.js` moves every point of the round van to the matching place on a squarer or taller one, so doors, windows, trim and lining all follow, and the baked light still fits. The other wheels, the roof loads and the kitchen's runners and legs come from `extras()` in `blender/van.py`; light them with `EXTRA=1 python3 bake.py OUT 1024 40`.

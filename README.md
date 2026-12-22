# The Cat Clearly Did Not Knock Over That Mug

[![make.fun · u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22) [![rank](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/qsc985/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/rank.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22) [![reward](https://make.fun/badge/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/qsc985/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22/reward.svg)](https://make.fun/bounty/u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22?utm_source=github&utm_medium=readme&utm_campaign=u-bryanphan-the-cat-clearly-did-not-knock-over-that-f5637f22)

A make.fun bounty entry: one square picture of a house cat sitting calmly
beside a freshly knocked-over coffee mug, acting completely innocent.

The orange tabby sits bolt upright, tail wrapped neatly around its paws,
enormous green eyes sliding sideways away from the scene, mouth a perfectly
flat line. One paw is still frozen in mid-air beside the tipped teal mug --
with a coffee drop falling from it. The spill spreads across the table,
coffee paw prints march through the foreground, and even the picture frame
on the wall is crooked. The cat was clearly never anywhere near it.

## How it works

`main.py` is pure Python standard library -- no Pillow, no system fonts.
It draws the scene procedurally on a 2048x2048 RGB canvas (scanline-filled
ellipses, polygons, capsules and arcs), box-downsamples to 1024x1024 for
anti-aliasing, and encodes the PNG itself with `zlib` and `struct`.

Run it with:

```sh
python3 main.py            # writes /output/entry.png
MAKEFUN_OUTPUT_DIR=. python3 main.py   # or override the output directory
```

Output: exactly 1024x1024 PNG, about 49 KB -- well under the 1 MiB cap.
The whole render takes roughly a second.

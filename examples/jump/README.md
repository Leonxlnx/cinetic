# Make the word jump

In the [Cinetic v3 film](https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.mp4), an underline bends under the weight of the last word. Watch the dot on the **j**. It leaves the page a moment after the letters, follows a higher arc and brings down a sheet of ink.

At 00:46, the editor changes one word. Try that edit in [ink.py](ink.py).

```python
ink = "Coral"
```

| Cobalt | Coral | Lagoon |
| :---: | :---: | :---: |
| ![Blue ink with tangerine droplets](cobalt.webp) | ![Red ink with violet droplets](coral.webp) | ![Turquoise ink with pink droplets](lagoon.webp) |

## Start with one frame

From the repository root, use a Python 3.10+ environment. The artwork and letter outlines are local.

```sh
python -m pip install numpy skia-python opencv-python-headless
python examples/jump/ink.py --frame 270
```

The unedited file produces `Cobalt-270.png` in your current directory. With the change above, the result is `Coral-270.png`. To try the third ink without editing the file, run `python examples/jump/ink.py --ink Lagoon --frame 270`.

## Render five seconds

With FFmpeg and libx264 on your path, run the example again without `--frame`.

```sh
python examples/jump/ink.py --output out/Jump.mp4
```

This produces 300 silent frames at 1920 × 1080 and 60 fps. The [Studio renderer](../../skills/cinetic-studio/scripts/stage.py) samples extra poses around the impact to smooth the movement. Use a fresh output name for each render. The film adds its own camera move, transition, music and sound effects.

## Look at the landing

- At frame 80, the underline pushes the letters off the page.
- Compare frames 224 and 225. The word compresses just before impact. Where would you put the sound of the ink striking the paper?
- At frame 270, inspect the edge of the print. In [spring.py](spring.py), the six colors in each palette run from shadow to highlight, followed by two accents for the droplets. Try swapping just those last two values.

Frame 225 here corresponds to frame 850 of [the full film](../launch). All frames in the example are numbered from zero. The [outline data](print.json) was drawn from [Hanken Grotesk](https://github.com/google/fonts/tree/main/ofl/hankengrotesk). The animation does not need a font installation or network access.

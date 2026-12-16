# Change the cover

Change a line of [cover.py](cover.py) to swap the artwork on a record and its sleeve. The four-second animation returns to its starting pose on every pass. For the ink edit in the Cinetic v3 film, see [Jump](../jump).

From a checkout of this repository, with Python 3.10+ and FFmpeg with libx264 on your path, run these commands from the repository root. Use your project’s Python environment.

```sh
python -m pip install numpy skia-python opencv-python-headless
python examples/loop/cover.py
```

You’ll get `Bloom.mp4` in your current directory. Change `cover = "Bloom"` to `cover = "Ripple"` or `cover = "Orbit"` and run the script again. Existing files are kept. Each take is a silent 1920 × 1080 loop at 60 fps.

| Bloom | Ripple | Orbit |
| :---: | :---: | :---: |
| ![Orange flower on pink](bloom.svg) | ![Coral rings over blue waves](ripple.svg) | ![Yellow planet with a red orbit](orbit.svg) |

The [drawing code](artwork.py) reads the three local SVGs and computes a pose from time. It switches the drawing order while the record and sleeve are apart, so the disc can pass in front on the way out and disappear behind the print on its way back. The bundled [Studio stage](../../skills/cinetic-studio/scripts/stage.py) samples the motion and encodes the result.

All three designs are original illustrations for the fictional record *Loop*. The artwork contains outlined lettering set in [Space Grotesk](https://github.com/floriankarsten/space-grotesk). There are no font files or network requests at render time.

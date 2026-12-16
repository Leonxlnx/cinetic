<h1 align="center">
  <a href="https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.mp4">
    <img src="https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.gif" alt="Cinetic v3 · Motion design for coding agents. A spinning car wheel becomes a vinyl record." width="752">
  </a>
</h1>

<p align="center">
  <a href="https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.mp4"><b>Watch with sound</b></a> · 60 seconds · 1080p60 ·
  <a href="https://github.com/Leonxlnx/cinetic/blob/media/cinetic-v3-launch.en.vtt">Captions</a> ·
  <a href="https://github.com/Leonxlnx/cinetic/blob/media/cinetic-v3-launch.credits.md">Credits</a>
</p>

A coding agent made this film with **Cinetic v3**. Give your agent a product, an audience and one thing to remember. Studio helps it write the script, animate the artwork, cut to music and check the export. You get the film **and the code to change it**.

<p align="center">
  <a href="#install-studio">Install Studio</a> ·
  <a href="examples/loop">Try the edit</a> ·
  <a href="examples/launch">Study the cut</a> ·
  <a href="docs/studio.md">Field guide</a>
</p>

## Install Studio

```sh
npx skills add Leonxlnx/cinetic --skill cinetic-studio
```

Or copy [`skills/cinetic-studio`](skills/cinetic-studio) into your agent’s skills directory. The [v3 download](https://github.com/Leonxlnx/cinetic/releases/tag/v3.0.0) contains the same folder as a ZIP and a `.skill` file. Pick one. Keep the folder name and contents intact.

**Claude Code plugin** · Run `/plugin marketplace add Leonxlnx/cinetic` and then `/plugin install cinetic@cinetic`. The plugin includes Studio and the [Cinetic 2 Remotion kit](docs/setup.md). Existing projects can continue using `cinetic`.

**Tools** · The direction guides work with your renderer. The bundled local tools use Python 3.10+ and FFmpeg with libx264 and ffprobe. For the full set, run this in the film project’s Python environment.

```sh
python -m pip install numpy scipy skia-python uharfbuzz opencv-python-headless
```

[Setup details and first commands](docs/studio.md#start-small) · [Read the skill](skills/cinetic-studio/SKILL.md) · [Using your own renderer](skills/cinetic-studio/references/tools.md) · [What’s new](CHANGELOG.md)

## Inside the launch film

**Try the edit at 00:50.** In [the record sleeve example](examples/loop), change `cover = "Bloom"` to `cover = "Ripple"`. Render the same four-second loop with a new jacket and a matching label. The artwork comes with the example.

**See how the cut works.** [Open the film’s edit map](examples/launch) to rehearse the copy without video or inspect the 39 sound cues against the frames they accompany.

## Try a brief

> Use $cinetic-studio to make a 20-second feature film for our translator. Show how the same invitation changes when you write to a friend instead of a new client. Deliver the movie with music, sound effects, credits and editable source.

A good cut can leave “Zeit?” still while “Haben Sie” becomes “Hast du”. The viewer sees formal German become familiar in one glance. The product only needs to open long enough to show how to change the tone.

> Use $cinetic-studio to explain why wheels look like they turn backwards on film. Make it clear without sound.

> Use $cinetic-studio to launch our lighting app. Turn the first drum hit into a wave of light across the stage.

Studio can start without a reference. If you have one, tell the agent which moment to study. It can compare the timing and movement in local files while building original artwork. The default landscape format is 1920 × 1080 at 60 fps. Specify another size or running time in the brief.

## Inside v3

| Creative decision | What Studio gives the agent |
| --- | --- |
| What should move first? | [Launch direction](skills/cinetic-studio/references/launch.md) and a [timed script rehearsal](skills/cinetic-studio/references/tools.md#play-the-words-before-there-is-a-movie) |
| What stays in place through a cut? | [Lettering and motion](skills/cinetic-studio/references/type-and-vfx.md) with measured baselines, outlines and spacing |
| How can one shot become another? | [Eight compositing effects](skills/cinetic-studio/references/effects.md) with runnable examples, masks and timing |
| Which score works with the picture? | [A local listening room](skills/cinetic-studio/references/tools.md#listen-against-one-picture) for matching levels, switching tracks and checking effects alone |
| Where does the edit slow down? | [Pace review](skills/cinetic-studio/references/effects.md#review-the-weak-seconds), [side-by-side playback](skills/cinetic-studio/references/tools.md#compare-two-moments) and [export checks](skills/cinetic-studio/references/tools.md#review-a-delivered-file) |

### See the effects in motion

From a checkout, render a silent test and a contact sheet with the optional dependencies installed. These commands write to `out/` in the current directory.

```sh
python skills/cinetic-studio/scripts/fx_preview.py --sheet out/FX.png --movie out/FX.mp4
python skills/cinetic-studio/scripts/tempo.py out/FX.mp4 --out out/pace.json --tail 1
```

Try `tempo.py` on a rough cut next. Play the quietest passage against the busiest one. Decide whether the viewer needs that pause before trimming it. [Explore the field guide](docs/studio.md) for worked examples.

## Contributing

Run `python evals/studio.py` to test an isolated copy of Studio, including the compositor, lettering, audio comparisons, encoding and export review. Add `--pack cinetic-studio.zip` to save the tested folder at a new path. CI also checks the existing Remotion kit. [Development notes](docs/studio-previews.md) cover the seven previews. [Release checks](docs/release/README.md) explain how to build and verify the downloads locally.

## License

[MIT](LICENSE) © 2026 Leonxlnx. The Studio sound catalog links to recordings under their own terms. Check the license for each recording and include any required credits with your film. The launch film and its third-party assets are separate from the skill package.

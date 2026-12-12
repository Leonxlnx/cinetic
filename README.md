<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" alt="cinetic" width="340">
  </picture>
</h1>

<p align="center"><b>Cinetic 3</b> · Studio preview 2</p>
<p align="center">One skill folder for directing, animating, scoring and checking a finished product film.</p>
<p align="center">
  <a href="skills/cinetic-studio/SKILL.md">Open the skill</a> ·
  <a href="#install-studio">Install Studio</a> ·
  <a href="skills/cinetic-studio/references/type-and-vfx.md">Product effects</a> ·
  <a href="skills/cinetic-studio/references/tools.md">Working examples</a>
</p>

## Give the agent a product and a goal

> Make a 45-second launch film for a music editor. Follow a recording through choosing a take, lining it up, arranging a section, changing the sound and playing the finished piece. Use the actual interface. Let us hear each change. Deliver a 1080p60 movie with credits.

The click in the original recording is still visible when its waveform lands in the arrangement. A filter opens and we hear it. The playhead crosses the join into the finished performance. The same sound connects several capabilities. The viewer can follow the edit with the sound off too.

A product name is enough to start. Studio checks the real product, finds a route through it, auditions music and tests a short, difficult passage before building the full film. A style reference is optional. For a feature-specific brief it stays within that feature.

## Install Studio

Copy [`skills/cinetic-studio`](skills/cinetic-studio) into your agent’s skills directory as `cinetic-studio`. Keep the folder intact. It works independently of this checkout. To install from this particular preview branch with the skills CLI, run these commands from a new directory.

```sh
git clone --depth 1 --branch v3/cinetic-3 https://github.com/Leonxlnx/cinetic.git
cd cinetic
npx skills add . --skill cinetic-studio
```

Ask your agent to use `$cinetic-studio` with the product and any constraints. The skill starts at 1920 × 1080 and 60 fps for a landscape launch. Put renders and the film project in a separate working directory.

## What ships in the folder

| Work | Where to start |
| --- | --- |
| Choose a story and connect real capabilities in a 45-second overview | [Directing](skills/cinetic-studio/references/directing.md) |
| Carry a real selection, image boundary or measured transient into the next shot | [Type and effects](skills/cinetic-studio/references/type-and-vfx.md) |
| Check actual fonts, fit one quiet line, shape native controls and stabilize changing values | [Lettering](skills/cinetic-studio/scripts/lettering.py) |
| Audition a score, index recordings, find attacks, cut a phrase and keep credits | [Sound](skills/cinetic-studio/scripts/sound.py) and [Rhythm](skills/cinetic-studio/scripts/rhythm.py) |
| Match a camera move, reveal part of a layer, compare music at equal loudness, resume and master | [Stage](skills/cinetic-studio/scripts/stage.py) |
| Compare a planned edit with decoded pictures, loop a beat and inspect full-size details | [Review](skills/cinetic-studio/scripts/review.py) |

Use a restrained sans throughout. Let the product fill the frame. Use a short centered line of regular or medium copy only if it adds information. The font helper checks family clues, declared weight, width and visible outlines. Inspect the result at actual size.

### What changes in this preview

- The opening identifies the product. Several related actions change the same material. A short insert or a hard cut can be the right transition.
- `stage.reveal_mask` limits an effect to the actual edge or selection. `stage.audition` compares local excerpts at a common loudness with their dynamics intact.
- `lettering.caption` checks a single line of new copy. `lettering.shape` retains control over the precise size and spacing of real interface text.
- `review.py --edit edit.json --html` adds a selectable edit list to the local player. The [format and example](skills/cinetic-studio/references/tools.md#review-a-delivered-file) include sample frames, actions, results and the time spent away from the product. The editor supplies the labels. Compare them with the decoded stills before signing off.

### Start small

The method works with an existing renderer. The bundled command-line tools use Python 3.10+ and FFmpeg with ffprobe. Use a project environment for optional packages. Add `numpy` for timing, exposure and mixing, `skia-python` and `uharfbuzz` for lettering, and `scipy` for signed distance fields. On a minimal Ubuntu host, include `libgl1 libegl1 libfontconfig1` and a local sans font for Skia. The [examples](skills/cinetic-studio/references/tools.md) show how to run each step.

```sh
python skills/cinetic-studio/scripts/sound.py suggest music --match breakbeat --shortlist 3
python skills/cinetic-studio/scripts/review.py --help
```

The folder contains source suggestions, never recordings or brand assets. Check licenses, confirm the product behavior, document any reconstructions and include the actual credits with the film.

## Using the Remotion kit

The [Cinetic 2 skill](skills/cinetic) and its [Remotion kit](skills/cinetic/kit) remain available for existing films and React projects. See the [Cinetic 2 guide](https://github.com/Leonxlnx/cinetic/blob/95252313ff821e8c450455e13bdf013acb557369/README.md) for its setup, credits and examples. The next-version preview is in `cinetic-studio`.

## Contributing

Run `python evals/studio.py` in a project environment with the optional packages and FFmpeg installed. The check copies the portable folder to a clean directory, checks text, a selective reveal and sound, encodes a short synthetic clip and inspects the edit against the final mux. It leaves no media in the repository. Add `--pack cinetic-studio.zip` to save just the verified folder. The Remotion checks still run separately in CI.

## License

[MIT](LICENSE), copyright (c) 2026 Leonxlnx.

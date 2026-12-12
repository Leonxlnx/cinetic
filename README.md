<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" alt="cinetic" width="340">
  </picture>
</h1>

<p align="center"><b>Cinetic 3</b> · Studio preview</p>
<p align="center">One skill folder for directing, animating, scoring and checking a finished product film.</p>
<p align="center">
  <a href="skills/cinetic-studio/SKILL.md">Open the skill</a> ·
  <a href="#install-studio">Install Studio</a> ·
  <a href="skills/cinetic-studio/references/type-and-vfx.md">Kinetic type</a> ·
  <a href="skills/cinetic-studio/references/tools.md">Working examples</a>
</p>

## Start with one action

> Make a 40-second launch film about turning a messy festival lineup into a sorted spreadsheet. Keep the same acts and times visible from the poster to the final cells. Use sans type, an original graphic world and a rhythmic soundtrack. Deliver a 1080p60 movie with credits.

The names on the poster have their own rhythms. The printed rules pick up those rhythms, carry the acts into order and finally settle into the rows of the sheet. The viewer can follow one act all the way through the real interaction.

That is how Studio uses a short prompt. It asks the agent to prove a product action, compare visual ideas, build the hardest move with its sound first, then finish the edit. A reference clip is optional. The deliverable is a playable film with an editable project.

## Install Studio

Copy [`skills/cinetic-studio`](skills/cinetic-studio) into your agent’s skills directory as `cinetic-studio`. Keep the folder intact. It works independently of this checkout. To install from this particular preview branch with the skills CLI, run these commands from a new directory.

```sh
git clone --depth 1 --branch v3/cinetic-3 https://github.com/Leonxlnx/cinetic.git
cd cinetic
npx skills add . --skill cinetic-studio
```

Ask your agent to use `$cinetic-studio` with a product, an action and a destination. The skill starts at 1920 × 1080 and 60 fps for a landscape launch. Put renders and the film project in a separate working directory.

## What ships in the folder

| Work | Where to start |
| --- | --- |
| Plan a motion design from a product and a sentence | [Directing](skills/cinetic-studio/references/directing.md) |
| Use a word as a mask, opening, surface or physical object | [Type and effects](skills/cinetic-studio/references/type-and-vfx.md) |
| Check actual fonts, shape connected glyphs, animate weight and width, measure counters and bevel real outlines | [Lettering](skills/cinetic-studio/scripts/lettering.py) |
| Audition a score, index recordings, find attacks, cut a phrase and keep credits | [Sound](skills/cinetic-studio/scripts/sound.py) and [Rhythm](skills/cinetic-studio/scripts/rhythm.py) |
| Register a handoff, expose subframes, resume interrupted shots and master a stereo mix | [Stage](skills/cinetic-studio/scripts/stage.py) |
| Decode a movie, inspect joins and cues, step through full-size details in a local player | [Review](skills/cinetic-studio/scripts/review.py) |

All new type starts with sans serif, including UI labels, captions, numbers and code. Check the actual shapes on a comparison sheet. The font helper flags common serif and script faces. Fonts with incomplete metadata still need a visual decision.

### Start small

The method works with an existing renderer. The bundled command-line tools use Python 3.10+ and FFmpeg with ffprobe. Use a project environment for optional packages. Add `numpy` for timing, exposure and mixing, `skia-python` and `uharfbuzz` for lettering, and `scipy` for signed distance fields. On a minimal Ubuntu host, include `libgl1 libegl1 libfontconfig1` and a local sans font for Skia. The [examples](skills/cinetic-studio/references/tools.md) show how to run each step.

```sh
python skills/cinetic-studio/scripts/sound.py suggest music --shortlist 3
python skills/cinetic-studio/scripts/review.py --help
```

The folder contains source suggestions, never recordings or brand assets. Check licenses, confirm the product behavior, document any reconstructions and include the actual credits with the film.

## Using the Remotion kit

The [Cinetic 2 skill](skills/cinetic) and its [Remotion kit](skills/cinetic/kit) remain available for existing films and React projects. See the [Cinetic 2 guide](https://github.com/Leonxlnx/cinetic/blob/95252313ff821e8c450455e13bdf013acb557369/README.md) for its setup, credits and examples. The next-version preview is in `cinetic-studio`.

## Contributing

Run `python evals/studio.py` in a project environment with the optional packages and FFmpeg installed. The check copies the portable folder to a clean directory, tests actual lettering, encodes a short synthetic clip and inspects the final mux. It leaves no media in the repository. Add `--pack cinetic-studio.zip` to save just the verified folder. The Remotion checks still run separately in CI.

## License

[MIT](LICENSE), copyright (c) 2026 Leonxlnx.

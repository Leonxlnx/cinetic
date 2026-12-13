<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" alt="cinetic" width="340">
  </picture>
</h1>

<p align="center"><b>Cinetic 3</b> · Studio preview 3</p>
<p align="center">One skill folder for directing, animating, scoring and checking a finished product film.</p>
<p align="center">
  <a href="skills/cinetic-studio/SKILL.md">Open the skill</a> ·
  <a href="#install-studio">Install Studio</a> ·
  <a href="skills/cinetic-studio/references/launch.md">Launch direction</a> ·
  <a href="skills/cinetic-studio/references/tools.md">Working examples</a>
</p>

## Give the agent a product and a goal

> Make a 45-second launch film for a tool that prints illustrations. Let the moving ink carry us from the first line to the finished edition. Show the real controls briefly, make the lettering part of the action and land on the centered mark. Deliver 1080p60 with music, sound design and credits.

A gap in a line of type makes space for an illustration. The paper advances, the first layer of color registers and a small change at the press reveals the center of the image. When the sheet comes free, that same opening becomes part of the closing mark.

Studio works from the product alone. It can also study the movements, timing and sound of a supplied film. For an original brand it develops a visual identity and a result worth showing. For an existing product it checks the actual design and functionality. A walkthrough can follow the same piece through more detailed steps.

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
| Give an original launch its visual idea and direct the most demanding transitions | [Launch direction](skills/cinetic-studio/references/launch.md) |
| Measure moving type, align vector contours and place a complete mark | [Motion](skills/cinetic-studio/scripts/motion.py) |
| Inspect the source cadence, scale changes and last picture of a local movie | [Film study](skills/cinetic-studio/scripts/study.py) |
| Choose a story and connect real capabilities in a 45-second overview | [Directing](skills/cinetic-studio/references/directing.md) |
| Carry a real selection, image boundary or measured transient into the next shot | [Type and effects](skills/cinetic-studio/references/type-and-vfx.md) |
| Check actual fonts, fit one quiet line, shape native controls and stabilize changing values | [Lettering](skills/cinetic-studio/scripts/lettering.py) |
| Audition a score, index recordings, find attacks, cut a phrase and keep credits | [Sound](skills/cinetic-studio/scripts/sound.py) and [Rhythm](skills/cinetic-studio/scripts/rhythm.py) |
| Match a camera move, reveal part of a layer, compare music at equal loudness, resume and master | [Stage](skills/cinetic-studio/scripts/stage.py) |
| Compare a planned edit with decoded pictures, loop a beat and inspect full-size details | [Review](skills/cinetic-studio/scripts/review.py) |

Use a restrained sans throughout. Give words a physical role in the change. The font helper checks family clues, declared weight, width and visible outlines. Inspect the result at actual size.

### What changes in this preview

- Launch films and demonstrations have separate directing guides. The [launch guide](skills/cinetic-studio/references/launch.md) includes nine examples of timing decisions and a method for working without a reference.
- `motion.row` centers measured text with live images. `motion.exchange` opens space before a cut. `motion.contour` matches selected points on two outlines. [`motion.imprint`](skills/cinetic-studio/references/tools.md#let-the-tip-leave-the-mark) leaves a mark exactly where the moving tip meets the surface. A [worked example](skills/cinetic-studio/references/tools.md#choreograph-a-line-and-a-change-of-shape) covers movement, masking and the final lockup.
- `study.py` points to frames worth reviewing, with optional optical tracking of broad scale changes. An estimate of visible bounds helps check the final composition on a uniform ground.
- `motion.Polyline` follows a drawn edge by distance. Use `motion.quad_gap` to find the frame where moving labels get too close.
- The [sound guide](skills/cinetic-studio/references/tools.md) covers 51 compositions by 14 artists and 40 sound sources. Rank tracks by timbre and skip links in earlier credit sheets.
- Run `review.py proof.mp4 --color-only` to check the first coded H.264 picture against the container before a long export. The result states which color fields were available.
- `review.py film.mp4 --edit edit.json --launch --html` checks timing, repeated camera moves, continuity and the closing mark. Loop an entire reading interval across a change of action. **Compare cut** switches between two local versions of the same length at the same time. The [example](skills/cinetic-studio/references/tools.md#measure-a-motion-reference) shows how to label the beats.

### Start small

The method works with an existing renderer. The bundled command-line tools use Python 3.10+ and FFmpeg with ffprobe. Use a project environment for optional packages. Add `numpy` for timing, exposure and mixing, `skia-python` and `uharfbuzz` for lettering, `scipy` for signed distance fields and optionally `opencv-python-headless` for optical tracking. On a minimal Ubuntu host, include `libgl1 libegl1 libfontconfig1` and a local sans font for Skia. The [examples](skills/cinetic-studio/references/tools.md) show how to run each step.

```sh
python skills/cinetic-studio/scripts/sound.py suggest music --prefer "plucked mechanical" --shortlist 3
python skills/cinetic-studio/scripts/study.py --help
python skills/cinetic-studio/scripts/review.py --help
```

The folder contains source suggestions, never recordings or brand assets. Check licenses, confirm the product behavior, document any reconstructions and include the actual credits with the film.

## Try a timing comparison

Use two of your own edits, or use the [eight sample films](https://github.com/Leonxlnx/cinetic-films/releases/tag/volume-five). Two of the fictional products show opposite changes. In *Sunday Fetch*, the words make space for the dog. In *A Print That Moves*, the photos collapse into letters. With the two original MP4s in your working directory, run the following command from this checkout.

```sh
python skills/cinetic-studio/scripts/study.py Wefto-Sunday-Fetch.mp4 Kiprill.mp4 --pair 118 505 --before .6 --after .95 --out work/two-entrances
```

Open `work/two-entrances/index.html` and use the arrow keys. Press **0** for the selected moment. Look for the first gap, the instant when both images and words are present, and what continues to move after the line is readable. To compare sound, use `--sound` and a new output directory. Keep excerpts private.

For a new product, make two versions of the hardest moment before committing to one. Align on a visible event such as the first drop of ink reaching the sheet. Use this [timing comparison](skills/cinetic-studio/references/tools.md#compare-two-moments) even when the clips run at different frame rates.

## Using the Remotion kit

The [Cinetic 2 skill](skills/cinetic) and its [Remotion kit](skills/cinetic/kit) remain available for existing films and React projects. See the [Cinetic 2 guide](https://github.com/Leonxlnx/cinetic/blob/95252313ff821e8c450455e13bdf013acb557369/README.md) for its setup, credits and examples. The next-version preview is in `cinetic-studio`.

## Contributing

Run `python evals/studio.py` in a project environment with the optional packages and FFmpeg installed. The check copies the portable folder to a clean directory, checks text, a selective reveal and sound, encodes a short synthetic clip and inspects the edit against the final mux. It leaves no media in the repository. Add `--pack cinetic-studio.zip` to save just the verified folder. The Remotion checks still run separately in CI.

## License

[MIT](LICENSE), copyright (c) 2026 Leonxlnx.

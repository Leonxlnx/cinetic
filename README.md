<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/brand/lockup-dark.svg">
    <img src="docs/brand/lockup-light.svg" alt="cinetic" width="340">
  </picture>
</h1>

<p align="center"><b>Cinetic 3</b> · Studio preview 7</p>
<p align="center">One skill folder for directing, animating, scoring and checking a finished product film.</p>
<p align="center">
  <a href="skills/cinetic-studio/SKILL.md">Open the skill</a> ·
  <a href="#install-studio">Install Studio</a> ·
  <a href="skills/cinetic-studio/references/launch.md">Launch direction</a> ·
  <a href="skills/cinetic-studio/references/tools.md">Working examples</a>
</p>

## Give the agent a product and a goal

> Make a short launch film for our translator. Show how a message to a new client changes when I realize I’m writing to an old friend. Tell it with the words themselves. Keep it legible on a phone. Deliver 1080p60 with music, sound design and credits.

The English question stays the same. In German, “Haben Sie Zeit?” becomes “Hast du Zeit?” The verb and pronoun change in a single gesture. “Zeit?” holds still. The translation window opens just long enough to show who makes that choice. Put the lines together without the interface first. Does the viewer understand why the change matters?

A row of results moves into place. How do you keep the smallest icon clear of a wide neighbor as the camera turns? [Space the projected edges](skills/cinetic-studio/references/tools.md#space-moving-silhouettes), then [follow the same movement in stereo](skills/cinetic-studio/references/tools.md#follow-the-picture-in-stereo). Check the result with the headline hidden and the camera still.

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
| Turn a selection, contour or image into an active transition | [Eight effects](skills/cinetic-studio/references/effects.md) |
| Find the slowest windows of a cut and compare two versions | [Pace review](skills/cinetic-studio/references/effects.md#review-the-weak-seconds) |
| Give an original launch its visual idea and direct the most demanding transitions | [Launch direction](skills/cinetic-studio/references/launch.md) |
| Anchor a group of words, let a phrase grow around a common baseline or change a value in place | [Kinetic lettering](skills/cinetic-studio/scripts/kinetic.py) |
| Measure moving type, align vector contours and place a complete mark | [Motion](skills/cinetic-studio/scripts/motion.py) |
| Inspect the source cadence, scale changes and last picture of a local movie | [Film study](skills/cinetic-studio/scripts/study.py) |
| Choose a story and connect real capabilities in a product overview | [Directing](skills/cinetic-studio/references/directing.md) |
| Carry a real selection, image boundary or measured transient into the next shot | [Type and effects](skills/cinetic-studio/references/type-and-vfx.md) |
| Check actual fonts, fit one quiet line, shape native controls and stabilize changing values | [Lettering](skills/cinetic-studio/scripts/lettering.py) |
| Audition a score, index recordings, find attacks, cut a phrase and keep credits | [Sound](skills/cinetic-studio/scripts/sound.py) and [Rhythm](skills/cinetic-studio/scripts/rhythm.py) |
| Make an audible frequency band drive a local gesture or a damped physical response | [Motion from a recording](skills/cinetic-studio/references/type-and-vfx.md#let-a-sound-move-one-part) |
| Compare scores at matched loudness, check mono or switch to effects alone with the picture in place | [Listening room](skills/cinetic-studio/references/tools.md#listen-against-one-picture) |
| Match a camera move, reveal part of a layer, compare music at equal loudness, resume and master | [Stage](skills/cinetic-studio/scripts/stage.py) |
| Compare a planned edit with decoded pictures, loop a beat and inspect full-size details | [Review](skills/cinetic-studio/scripts/review.py) |

Use a restrained sans throughout. Give words a physical role in the change. The font helper checks family clues, declared weight, width and visible outlines. Inspect the result at actual size.

### What changes in this preview

An open brief gets a duration shaped by its material. The [effects toolbox](skills/cinetic-studio/references/effects.md) includes eight operations on original test plates. Use a selection to advance the new image, transfer ink between two shapes or let several examples pass behind one stable line. Play the tests locally with NumPy, OpenCV and FFmpeg installed. These commands create new outputs in the current directory.

```sh
python skills/cinetic-studio/scripts/fx_preview.py --sheet FX.png --movie FX.mp4
python skills/cinetic-studio/scripts/tempo.py rough.mp4 --out pace.json --tail 1.2
```

The second command takes your rough cut. It identifies windows of low visual activity and a contrasting stretch. Watch each passage before deciding whether to tighten the edit. The measurements describe movement and leave artistic judgment to the editor.

### More tools for launch films

- [Study a gesture at its source rate](skills/cinetic-studio/references/tools.md#read-every-other-frame) with numbered contact sheets. Separate a four-up reel into independent shots. In the [side-by-side player](skills/cinetic-studio/references/tools.md#compare-two-moments), draw a box over each line and press **D** to compare movement in the words and their surroundings.
- [Give the words a place to land](skills/cinetic-studio/references/type-and-vfx.md#one-place-to-read). Compare three ways to add a thought without a large typographic jump. Start with one line, keep the baseline still and let the next detail form in the space it opens.
- [Check the change of background](skills/cinetic-studio/references/type-and-vfx.md#keep-a-line-clear-at-a-change-of-ground) at phone size. Compare the same image with and without a word to catch a letter disappearing against a passing highlight.
- [Build a visual rule](skills/cinetic-studio/references/launch.md#develop-one-visual-rule) from a property of the product. Work out how the rule can transfer between typography, a physical effect and a real product state.
- [Let a recording shape the picture](skills/cinetic-studio/references/launch.md#let-a-recording-change-the-picture). Pick an expressive movement, a contrasting voice, a break and a resolved ending. The offline source list now includes performances of Bach, Borodin, Mendelssohn, Mozart and Smetana, plus new film cues, field recordings and instrument samples.
- [Compare the complete mixes](skills/cinetic-studio/references/tools.md#listen-against-one-picture) in a browser. Switch versions against one cut, replay the phrase with a lead-in, check the mono image and reveal the recording names when ready.

### Give type a leading role

- [Direct the launch](skills/cinetic-studio/references/launch.md) from the visible words. Compare three routes to a specific promise, work out what moves inside each shot and decide where the viewer needs a moment to read.
- [Shape a phrase](skills/cinetic-studio/references/type-and-vfx.md#active-typography) and choose which groups have to move. The `kinetic` module includes a split, a rolling exchange, selective focus, [ink moving between silhouettes](skills/cinetic-studio/references/type-and-vfx.md#let-one-stroke-open-into-letters) and a local pixel pass.
- [Rehearse the copy](skills/cinetic-studio/references/tools.md#read-the-script-on-its-own) before rendering with `review.py --plan edit.json --seconds 45 --fps 60`. Check exact phrases, reading intervals and gaps. Add `--html` to play a [timed rehearsal](skills/cinetic-studio/references/tools.md#play-the-words-before-there-is-a-movie) against a local score, or compare the language across several plans. After export, open **Script** in the local review player. Try **Words only** at the pace of the real cut.

### Other tools in Studio

- `motion.row` centers measured text with live images. `motion.exchange` opens space before a cut. `motion.contour` matches selected points on two outlines. [`motion.imprint`](skills/cinetic-studio/references/tools.md#let-the-tip-leave-the-mark) leaves a mark exactly where the moving tip meets the surface. A [worked example](skills/cinetic-studio/references/tools.md#choreograph-a-line-and-a-change-of-shape) covers movement, masking and the final lockup.
- `study.py` points to frames worth reviewing, with optional optical tracking of broad scale changes. An estimate of visible bounds helps check the final composition on a uniform ground.
- `motion.Polyline` follows a drawn edge by distance. Use `motion.quad_gap` to find the frame where moving labels get too close.
- The [sound guide](skills/cinetic-studio/references/tools.md) covers 70 music selections by 18 artists or ensembles and 57 sound sources. Rank tracks by timbre and skip links in earlier credit sheets.
- Run `review.py proof.mp4 --color-only` to check the first coded H.264 picture against the container before a long export. The result states which color fields were available.
- `review.py film.mp4 --edit edit.json --launch --html` checks timing, repeated camera moves, continuity and the closing mark. Loop an entire reading interval across a change of action. **Compare cut** switches between two local versions of the same length at the same time. The [example](skills/cinetic-studio/references/tools.md#read-the-script-on-its-own) shows how to label the beats.

### Start small

The method works with an existing renderer. The bundled command-line tools use Python 3.10+ and FFmpeg with ffprobe. Use a project environment for optional packages. Add `numpy` for timing, exposure and mixing, `skia-python` and `uharfbuzz` for lettering, `scipy` for signed distance fields and optionally `opencv-python-headless` for optical tracking. On a minimal Ubuntu host, include `libgl1 libegl1 libfontconfig1` and a local sans font for Skia. The [examples](skills/cinetic-studio/references/tools.md) show how to run each step.

```sh
python skills/cinetic-studio/scripts/sound.py suggest music --prefer "harp winds cinematic" --shortlist 4
python skills/cinetic-studio/scripts/listen.py --help
python skills/cinetic-studio/scripts/study.py --help
python skills/cinetic-studio/scripts/review.py --help
```

The folder contains source suggestions, never recordings or brand assets. Check licenses, confirm the product behavior, document any reconstructions and include the actual credits with the film.

## Let the ear choose

Try this in a private working directory with two original stereo mixes trimmed to the same cut. Use a constant-rate H.264 picture that starts at zero.

```sh
python skills/cinetic-studio/scripts/listen.py a.wav b.wav --picture cut.mp4 --compare --speaker --out work/mixes
```

Open `work/mixes/index.html` and use the brackets to switch takes at the same moment. Does the smaller sound still read when the music returns? The comparison applies a constant gain to each copy and checks the decoded levels. **Small speaker** is a bandwidth-limited mono test. Check a real device before delivery. The optional [cues](skills/cinetic-studio/references/tools.md#listen-against-one-picture) turn the most important phrases into short loops.

## Study a launch without the brief

[Watch ten 45-second films](https://github.com/Leonxlnx/cinetic-films/releases/tag/volume-six) or download a pair of masters from **Assets**. Each uses a different score. Eight films demonstrate real tools with reconstructed screens, including the June 2026 version of Cursor. Sylloom and Huekin are original concepts.

Try the following exercises from this checkout, with the two MP4s in the working directory. Both commands also work on your own films.

```sh
python skills/cinetic-studio/scripts/study.py Descript-Word-by-Word.mp4 Slack-Huddles-Before-Noon.mp4 --first-look --out work/openings
```

Show someone just `01-open.png` and `02-open.png`. What does the product do? When would they use it? Ask before revealing the remaining pictures. Note anything the viewer had to guess, then check those moments in the full film. These samples help you test meaning. Watch at normal speed to judge the timing.

## Try a timing comparison

```sh
python skills/cinetic-studio/scripts/study.py Descript-Word-by-Word.mp4 Slack-Huddles-Before-Noon.mp4 --pair 1256 1223 --before .6 --after .95 --sound --out work/inside-the-word
```

Open `work/inside-the-word/index.html`. Press **0** for the selected moment, then use the arrows. In *Word by Word*, moving “three” moves its entire shot. Follow the stage light through the h. In *Before Noon*, two editors agree on a cover. Its blue pattern fills the word they choose. Both shots move an image through type. One explains how editing works, the other reveals a decision. Switch the audio to compare the accents. Keep the excerpts private.

With the [earlier films](https://github.com/Leonxlnx/cinetic-films/releases/tag/volume-five), compare `Wefto-Sunday-Fetch.mp4` at frame 118 with `Kiprill.mp4` at frame 505. In one, words make space for the dog. In the other, photos collapse into letters. Choose a new output directory for each comparison.

For a new product, make two versions of the hardest moment before committing to one. Align on a visible event such as the first letter that changes in a translation. Use this [timing comparison](skills/cinetic-studio/references/tools.md#compare-two-moments) even when the clips run at different frame rates.

## Using the Remotion kit

The [Cinetic 2 skill](skills/cinetic) and its [Remotion kit](skills/cinetic/kit) remain available for existing films and React projects. See the [Cinetic 2 guide](https://github.com/Leonxlnx/cinetic/blob/95252313ff821e8c450455e13bdf013acb557369/README.md) for its setup, credits and examples. The next-version preview is in `cinetic-studio`.

## Contributing

Run `python evals/studio.py` in a project environment with the optional packages and FFmpeg installed. The check copies the portable folder to a clean directory, checks text, a selective reveal, audio comparisons and cue loops, encodes a short synthetic clip and inspects the edit against the final mux. It leaves no media in the repository. Add `--pack cinetic-studio.zip` to save just the verified folder. The Remotion checks still run separately in CI.

## License

[MIT](LICENSE), copyright (c) 2026 Leonxlnx.

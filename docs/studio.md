# Studio field guide

[Install Cinetic v3](../README.md#install-studio) · [Examples](../README.md#try-a-brief) · [Study the launch film](../examples/launch)

Commands below assume you have cloned the repository. When working on a film, use the path to your copy of the Studio folder and keep the output in a separate project.

## What ships in the folder

| Work | Where to start |
| --- | --- |
| Turn the words in a launch, explainer or title sequence into a visual action | [Graphic storytelling](../skills/cinetic-studio/references/motion-design.md) and [graphic.py](../skills/cinetic-studio/scripts/graphic.py) |
| Keep a filmed action in register while the lettering opens | [Play footage through type](../skills/cinetic-studio/references/tools.md#play-footage-through-type) |
| Turn a selection, contour or image into an active transition | [Nine effects](../skills/cinetic-studio/references/effects.md) |
| Find the slowest windows of a cut and compare two versions | [Pace review](../skills/cinetic-studio/references/effects.md#review-the-weak-seconds) |
| Give an original launch its visual idea and direct the most demanding transitions | [Launch direction](../skills/cinetic-studio/references/launch.md) |
| Anchor a group of words, let a phrase grow around a common baseline or change a value in place | [Kinetic lettering](../skills/cinetic-studio/scripts/kinetic.py) |
| Measure moving type, align vector contours and place a complete mark | [Motion](../skills/cinetic-studio/scripts/motion.py) |
| Inspect the source cadence, scale changes and last picture of a local movie | [Film study](../skills/cinetic-studio/scripts/study.py) |
| Choose a story and connect real capabilities in a product overview | [Directing](../skills/cinetic-studio/references/directing.md) |
| Carry a real selection, image boundary or measured transient into the next shot | [Type and effects](../skills/cinetic-studio/references/type-and-vfx.md) |
| Check actual fonts, fit one quiet line, shape native controls and stabilize changing values | [Lettering](../skills/cinetic-studio/scripts/lettering.py) |
| Audition a score, index recordings, find attacks, cut a phrase and keep credits | [Sound](../skills/cinetic-studio/scripts/sound.py) and [Rhythm](../skills/cinetic-studio/scripts/rhythm.py) |
| Make an audible frequency band drive a local gesture or a damped physical response | [Motion from a recording](../skills/cinetic-studio/references/type-and-vfx.md#let-a-sound-move-one-part) |
| Compare scores at matched loudness, check mono or switch to effects alone with the picture in place | [Listening room](../skills/cinetic-studio/references/tools.md#listen-against-one-picture) |
| Match a camera move, reveal part of a layer, compare music at equal loudness, resume and master | [Stage](../skills/cinetic-studio/scripts/stage.py) |
| Compare a planned edit with decoded pictures, loop a beat and inspect full-size details | [Review](../skills/cinetic-studio/scripts/review.py) |

Use a restrained sans throughout. Give words a physical role in the change. The font helper checks family clues, declared weight, width and visible outlines. Inspect the result at actual size.

## Open a study

Open [studies.html](../skills/cinetic-studio/assets/studies.html) from the installed folder in a browser. It works offline without Python or FFmpeg. Use **1** to **4** to switch between Palette, Time zones, Undo and Stagger. In Stagger, pause at frame 350 and try the same action with four different delays. Space plays or pauses. Use the arrow keys to step or pick a drawing from the list. Select **Type only** or **Artwork only** to see how each layer earns its place. [Try these frames](../skills/cinetic-studio/references/motion-design.md#try-the-live-studies).

To export a study, [render a Canvas movie by frame number](../skills/cinetic-studio/references/tools.md#export-a-canvas-by-frame). For a new browser film, the same interface accepts a custom drawing function. Use the integer clock to hold an edit and the fractional clock to expose movement through it.

## Try a line of your own

Open [Phrasing](../skills/cinetic-studio/assets/phrasing.html). Split a short line with `|` and use **Add sound** to try it against a voice or a beat. Set the starts, save a take, then change how soon the words make space. Press **A** outside a field to compare the same moment. Use **Save HTML** for a standalone 2.5-second shot with the ink baked in, or **Copy Python** for editable type. The saved shot can go straight into the Canvas renderer. Mix the audio separately. [Set the font and draw your line](../skills/cinetic-studio/references/tools.md#time-a-single-line).

## Animate a question

Start with one specific change. If the audience needs to compare colors, take the color out of the sentence and use it in the comparison. If a reader can remove a pause in a recording, let a gap between words open into the actual silence.

The silent [color study](../skills/cinetic-studio/scripts/graphic_study.py) uses the same lettering for the question, both samples and part of the transition. Use a regular or medium weight sans font you have permission to use. The sheet needs NumPy, skia-python and uharfbuzz. For the MP4 add FFmpeg with libx264. Pick unused paths.

```sh
python skills/cinetic-studio/scripts/graphic_study.py --font "fonts/Medium.ttf" --sheet out/Blue.png
python skills/cinetic-studio/scripts/graphic_study.py --font "fonts/Medium.ttf" --movie out/Blue.mp4 --height 540 --samples 2
```

Read the [timed breakdown](../skills/cinetic-studio/references/motion-design.md#watch-a-complete-example). Try moving the comparison six frames later. Which frame first makes it clear that the samples came from the same word? Measure from that frame to the next change of meaning. A second event in the image can start inside that window if it leaves the comparison intact.

For a real brief, write a fresh passage and choose the smallest part of the toolkit that can animate it. A moving baseline, a clean cut and the careful placement of two words may do the work.

## Follow a decision

[Threadway](../skills/cinetic-studio/scripts/launch_study.py) is a fictional app that finds decisions in conversations, opens the original message and assigns follow-ups. Its fourteen-second silent launch carries one piece of dialogue through all three changes. Try the contact sheet first. Also watch the moving version at phone width. Can you tell what Sam needs to do, and who asked?

```sh
python skills/cinetic-studio/scripts/launch_study.py --font "fonts/Medium.ttf" --sheet out/Threadway.png
python skills/cinetic-studio/scripts/launch_study.py --font "fonts/Medium.ttf" --movie out/Threadway.mp4 --height 540 --samples 2
```

Use the same dependencies as for the color study. Choose a regular or medium sans with a single closed bowl in p and P. The drawings live in the source. Try changing the face and stepping through [the turns of the story](../skills/cinetic-studio/references/motion-design.md#direct-a-launch-with-several-features). Does the dialogue still fit? Watch the avatar pass the first letter of the name. The overpass moves to make room for the measured ink, including the portrait. The `--samples` option controls the maximum exposures on moving frames. Keep it at 1 for a very quick proof or increase it to inspect motion blur.

## Run the effects toolbox

An open brief gets a duration shaped by its material. The [effects toolbox](../skills/cinetic-studio/references/effects.md) includes nine operations on original test plates. Use a selection to advance the new image, transfer ink between two shapes or let several examples pass behind one stable line. Use NumPy and OpenCV for the offline effects player. Press a number to choose a move, then step through its three marked moments. For the MP4 add FFmpeg. These commands create new outputs in the current directory.

```sh
python skills/cinetic-studio/scripts/fx_preview.py --html moves.html
python skills/cinetic-studio/scripts/fx_preview.py --sheet FX.png --movie FX.mp4
python skills/cinetic-studio/scripts/tempo.py rough.mp4 --out pace.json --tail 1.2
```

The last command takes your rough cut. It identifies windows of low visual activity and a contrasting stretch. Watch each passage before deciding whether to tighten the edit. The measurements describe movement and leave artistic judgment to the editor.

### More tools for launch films

- [Study a gesture at its source rate](../skills/cinetic-studio/references/tools.md#read-every-other-frame) with numbered contact sheets. Add `--html` to play the sampled pictures, mark the readable interval and loop a transfer. Separate a four-up reel into independent shots. In the [side-by-side player](../skills/cinetic-studio/references/tools.md#compare-two-moments), draw a box over each line and press **D** to compare movement in the words and their surroundings.
- [Draw a textured stroke](../skills/cinetic-studio/references/graphic-tools.md#draw-part-of-a-textured-stroke). Preserve the timing of the hand. Let the same material [straighten into an editable strip](../skills/cinetic-studio/references/graphic-tools.md#unroll-a-painting-into-a-control).
- [Give the words a place to land](../skills/cinetic-studio/references/type-and-vfx.md#one-place-to-read). Compare three ways to add a thought without a large typographic jump. Start with one line, keep the baseline still and let the next detail form in the space it opens.
- [Check the change of background](../skills/cinetic-studio/references/type-and-vfx.md#keep-a-line-clear-at-a-change-of-ground) at phone size. Compare the same image with and without a word to catch a letter disappearing against a passing highlight.
- [Build a visual rule](../skills/cinetic-studio/references/launch.md#develop-one-visual-rule) from a property of the product. Work out how the rule can transfer between typography, a physical effect and a real product state.
- [Let a recording shape the picture](../skills/cinetic-studio/references/launch.md#let-a-recording-change-the-picture). Pick an expressive movement, a contrasting voice, a break and a resolved ending. The offline source list includes performances of Bach, Borodin, Mendelssohn, Mozart and Smetana, plus new film cues, field recordings and instrument samples.
- [Compare the complete mixes](../skills/cinetic-studio/references/tools.md#listen-against-one-picture) in a browser. Switch versions against one cut, replay the phrase with a lead-in, check the mono image and reveal the recording names when ready.

### Give type a leading role

- [Direct the launch](../skills/cinetic-studio/references/launch.md) from the visible words. Compare three routes to a specific promise, work out what moves inside each shot and decide where the viewer needs a moment to read.
- [Shape a phrase](../skills/cinetic-studio/references/type-and-vfx.md#active-typography) and choose which groups have to move. The `kinetic` module includes a split, a rolling exchange, selective focus, [ink moving between silhouettes](../skills/cinetic-studio/references/type-and-vfx.md#let-one-stroke-open-into-letters) and a local pixel pass.
- [Carry the lettering into the artwork](../skills/cinetic-studio/references/graphic-tools.md#let-the-line-follow-the-subject). Try a line of type that follows a curve in rigid groups. Compare it with the same line printed onto a bending image. See which makes the meaning clearer at full speed.
- Compare how a word meets a wave of color at three radii. Use [the ink proof](../skills/cinetic-studio/references/graphic-tools.md#paint-moving-ink) to check which small strokes survive.
- [Rewrite a sentence](../skills/cinetic-studio/references/graphic-tools.md#rewrite-a-line) on a moving baseline, [vary the weight of one word](../skills/cinetic-studio/references/graphic-tools.md#let-pressure-change-one-word) or [match two outlines](../skills/cinetic-studio/references/graphic-tools.md#give-a-stroke-another-job) at chosen corners. A text cursor can become a play button on the first syllable. For fine detail, [draw a streak or lift grains](../skills/cinetic-studio/references/effects.md#leave-a-trail) directly from a word.
- [Rearrange a collection](../skills/cinetic-studio/references/graphic-tools.md#move-a-collection-around-the-read) around a fixed phrase. Reserve an area for the letters, move real images into measured positions and check for overlap between frames.
- [Rehearse the copy](../skills/cinetic-studio/references/tools.md#read-the-script-on-its-own) before rendering with `review.py --plan edit.json --seconds 45 --fps 60`. Check exact phrases, reading intervals and gaps. Add `--html` to play a [timed rehearsal](../skills/cinetic-studio/references/tools.md#play-the-words-before-there-is-a-movie) against a local score, or compare the language across several plans. After export, open **Script** in the local review player. Try **Words only** at the pace of the real cut.

### Other tools in Studio

- `motion.row` centers measured text with live images. `motion.exchange` opens space before a cut. `motion.contour` matches selected points on two outlines. [`motion.imprint`](../skills/cinetic-studio/references/tools.md#let-the-tip-leave-the-mark) leaves a mark exactly where the moving tip meets the surface. A [worked example](../skills/cinetic-studio/references/tools.md#choreograph-a-line-and-a-change-of-shape) covers movement, masking and the final lockup.
- `study.py` points to frames worth reviewing, with optional optical tracking of broad scale changes. An estimate of visible bounds helps check the final composition on a uniform ground.
- `motion.Polyline` follows a drawn edge by distance. Use `motion.quad_gap` to find the frame where moving labels get too close.
- The [sound guide](../skills/cinetic-studio/references/tools.md) covers 70 music selections by 18 artists or ensembles and 57 sound sources. Rank tracks by timbre and skip links in earlier credit sheets.
- Run `review.py proof.mp4 --color-only` to check the first coded H.264 picture against the container before a long export. The result states which color fields were available.
- `review.py film.mp4 --edit edit.json --launch --html` checks timing, repeated camera moves, continuity and the closing mark. Loop an entire reading interval across a change of action. Mark an [approach, contact and result](../skills/cinetic-studio/references/tools.md#inspect-a-join) in the edit. The **Joins** view loops that interval across cuts. Open **Frames** to examine the contact at full size. **Compare cut** switches between two local versions of the same length at the same time. The [example](../skills/cinetic-studio/references/tools.md#read-the-script-on-its-own) shows how to label the beats.

### Start small

The method works with an existing renderer. The bundled command-line tools use Python 3.10+ and FFmpeg with ffprobe. Use a project environment for optional packages. Add `numpy` for timing, exposure and mixing, `skia-python` and `uharfbuzz` for lettering, `scipy` for signed distance fields and `opencv-python-headless` for the compositor, the effects preview and optical tracking. On a minimal Ubuntu host, include `libgl1 libegl1 libfontconfig1` and a local sans font for Skia. The [examples](../skills/cinetic-studio/references/tools.md) show how to run each step.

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

Open `work/mixes/index.html` and use the brackets to switch takes at the same moment. Does the smaller sound still read when the music returns? The comparison applies a constant gain to each copy and checks the decoded levels. **Small speaker** is a bandwidth-limited mono test. Check a real device before delivery. The optional [cues](../skills/cinetic-studio/references/tools.md#listen-against-one-picture) turn the most important phrases into short loops.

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

For a new product, make two versions of the hardest moment before committing to one. Align on a visible event such as the first letter that changes in a translation. Use this [timing comparison](../skills/cinetic-studio/references/tools.md#compare-two-moments) even when the clips run at different frame rates.

## Check the standalone pages

For contributors, `python evals/studio_browser.py` opens a newly packed copy of the studies and Phrasing in a temporary, offline browser. It checks seeking, layers, layout, timing, exported Python syntax and the local audio clock. It requires the Python Playwright package and a local Chromium browser. Add `--channel chrome` to use an installed Chrome and `--font path/to/Medium.ttf` to try a different local sans. Add `--export` with NumPy, OpenCV and FFmpeg to render all four study stills and check timing, transparency and cut boundaries on an actual MP4. These test dependencies are optional.

## Using the Remotion kit

The [Cinetic 2 skill](../skills/cinetic) and its [Remotion kit](../skills/cinetic/kit) remain available for existing films and React projects. See the [Cinetic 2 guide](https://github.com/Leonxlnx/cinetic/blob/95252313ff821e8c450455e13bdf013acb557369/README.md) for its setup, credits and examples. Choose `cinetic-studio` for the portable v3 skill.

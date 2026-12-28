# Cinetic v3 development notes

The 3.1 field tests are followed by the seven previews that led to [Cinetic v3](../CHANGELOG.md#300). The previews are listed from newest to oldest.

## Studio 3.1 field tests

Four short briefs went to fresh agent contexts with working copies of Studio at different points in development. Each agent got its own workspace, a brief, local tools and access to typefaces. No reference reel or earlier conversation was supplied. The cuts were silent. We looked for editorial decisions that were easy to miss in a test of the renderer.

| Draft | What came across | Where the cut lost energy | Change to Studio |
| --- | --- | --- | --- |
| Looplane · 10 s | A chosen train car opened onto the right exit. | The words mostly captioned a complete illustration. | Hide the copy. Look for an action the lettering can carry across the cut. |
| Foliojet · 12 s | Three red circles connected the saved images to a color search. | The opening spent three shots establishing the same fact. | Check what someone can name after two seconds. Try moving the first consequence earlier. |
| Threadway · 14 s | A clear reply identified a decision and its owner. | The same quote appeared twice while a line connected the two copies. | Test the middle without explanatory labels. Turn the selected words themselves into a task. |
| Glide · 14 s | The word “you” became a cursor label. The illustration followed it. | More turns demonstrated the same behavior. | After the first turn, try the interaction on the rest of the sentence. Check clearances at every crossing. |

These observations informed the [graphic direction guide](../skills/cinetic-studio/references/motion-design.md). The [Threadway source](../skills/cinetic-studio/scripts/launch_study.py) is a directed revision. It uses the same premise and timing as the first rough cut. The tests used different revisions and render settings and received editorial review. They establish no win rate or benchmark for a particular model.

### Try a fresh brief

For a new test, give the agent only the unpacked skill and one prompt. Keep the product constant across the first two runs. Give both runs the same tools, time budget and font choices. Use a fresh directory and conversation each time. The third prompt checks that the graphic treatment leaves room for an explicit physical brief.

1. *Use Cinetic Studio to make a 20-second launch film in English for Margin. It’s a fictional reader that turns highlights into flashcards. Show one example I can remember. Include music and sound effects.*
2. *Use Cinetic Studio to show a new reader how to select a sentence in Margin, turn it into a flashcard, edit the question and test the card. Show each step in the fictional app. Make a 20-second English tutorial.*
3. *Make a 15-second photographic ad for the fictional Margin Light. A slim reading light unfolds from a bookmark. Show how the light falls on the page. No headlines. End on the mark.*

Watch the first pass on mute at phone width. Write down what happens, then check against the brief. For the launch, can you repeat a specific question and answer? What did the animation contribute? For the tutorial, can you point to the controls in order? For the physical ad, does the unfolding light change the page in a way that follows the hinge? Listen again for a moment when sound makes an action clearer.

Pick the weakest second. Save its first clear frame, the busiest frame and the first visible result. Make one change, then [compare both edits](../skills/cinetic-studio/references/tools.md#compare-two-moments) on the same clock. Keep the original and the revision distinct in the record. [Automated checks](studio.md#check-the-standalone-pages) cover timing and delivery. A viewer still has to judge the story.

## Studio preview 7

- Studio chooses a running time from the actual story for open briefs. An explicit length stays in force.
- The effects toolbox includes eight operations with runnable examples, from a resolution cut through a moving field to a transfer of real ink between two masks. The examples generate original plates locally.
- A pace review locates quiet intervals in an exported movie and compares changes at its center and edges on a common time scale.

## Studio preview 6

- Launch direction tests what the product can communicate with the headline hidden. It covers app identity, interface detail, controlled depth and feedback on intermediate frames.
- `stage.row_offsets` keeps the visible edges of moving shapes apart. It can center a row with uniform gaps or make the smallest corrections to independent paths.
- `Cue.follow` balances an effect against a projected path on the film clock. Mix, contact and sync checks use the same positions after a change of speed or direction.

## Studio preview 5

- A reading line can keep its position as a word changes. The guide shows how to compare movement in two parts of the frame and organize the cut around the actual product.
- The local listening room supports soundtrack comparisons over one picture and a separate effects pass. The audio tools can use attacks in a recording to drive motion.

## Studio preview 4

- The launch guide starts with the visible script. It covers distinct approaches for a series, matching brand typography, changing pace within a shot and designing a transition around what the words mean.
- `kinetic.py` fits a phrase by its shaped bounds and composes word-level motion, focus, split masks, rolling replacements and a local pixel effect. Smaller captions retain their original controls.
- `review.py --plan` reads the edit before a render. It checks explicit reading windows and reports the length and position of planned reads. The offline player adds script navigation and a timed **Words only** rehearsal.
- Before making the first movie, play the words at speed with a local score or compare the same instant across multiple scripts. Identify repeated lines in a series.
- Scrubbing the script now takes the position from the slider before pausing playback. Select the clock to link to a specific script and frame.
- `study.py --first-look` samples the opening and remainder in two separate, unlabelled grids. Editors can check what survives at phone size before revealing the brief.
- After export, review each line in five decoded frames. Inspect the moment before the line clears, the first clear frame, the midpoint, the last clear frame and the picture that follows.
- `SharedText` follows a continuous set of letters through two complete lines. It checks the outlines, accounts for spacing and lets the surrounding words change independently.
- `InkFlow` transfers ink within the columns of a pair of shapes. It preserves empty space, holes in the letters and partial edge coverage.
- Eight more compositions and one more artist bring the searchable music index to 59 pieces by 15 artists.
- The standalone evaluation checks the new lettering tools, the plan and an annotated export from a clean copy of the folder.

## Studio preview 3

- A dedicated launch guide brings kinetic type, material transformations and musical timing into the first storyboards. Real and fictional products take separate routes through the brief.
- The new motion module fits images between shaped words, pairs contour landmarks, staggers arrivals and centers the visible bounds of a complete signature.
- A local film study tool identifies broad changes of scale, short reversals and possible issues on a flat closing frame. Optical tracking is optional.
- `study.py --pair` aligns two moments in an offline player. Step through both cuts at their source timings, compare local changes or listen to the same event on each track.
- Launch review in the local player supports notes on the dominant movement, the connection between shots and the first readable frame. Reading intervals can cross an action boundary. Compare two cuts locally at the same position or replay a chosen passage.
- Follow a drawn path by distance and test clearance between moving labels, even on tilted surfaces.
- Check the color tags in a short H.264 proof before rendering the full film. Web review reports differences between the MP4 container and the first coded picture.
- `motion.imprint` follows moving tips between frames. Pressure, contact time and drying determine the two masks. A worked example covers two bristles moving over the same page.
- Nine more tracks and nine more sound sources join the offline catalog. Music searches can rank soft preferences and exclude source pages linked in earlier credit sheets.

## Studio preview 2

- Studio now directs a complete task across several product capabilities, with an early product reveal, restrained typography and effects tied to visible changes.
- A single-line caption helper measures margins, weight, width and actual stem shape while retaining the separate low-level controls for native labels.
- Moving thumbnails can blend cached image sizes according to their projected dimensions. A Skia example and a shutter spacing test cover two common sources of flicker and double edges.
- Layer reveals accept antialiased selections and timing fields. Optional local cells let a short effect follow the source geometry.
- Audition two to eight licensed local excerpts at matched loudness with a shared headroom constraint. The offline source guide now includes 42 compositions by eight artists.
- A frame-indexed edit list adds decoded beat sheets, a loop for each beat and questions about time spent away from the product to the offline review player.
- The Remotion guidance also defaults to restrained product typography. Existing renders and project APIs are unchanged.

## Studio preview 1

- The standalone skill lives in `skills/cinetic-studio`. A single folder holds the directing method, tools and local review player. It can start from a product brief alone.
- New films use sans serif throughout. A type check reads font metadata and produces an outline specimen. The lettering tool supports variable axes, complete shaped runs, contour traces, measured counter openings and distance fields for real depth.
- The stage supports camera registration, subframe exposure, resumable segments, music edits, ducking, measured cue timing and two-pass mastering.
- Every resumed join checks both presentation and decode timing, including short final segments. A separate click check measures the onset and peak after trim, speed, direction and pan, before testing placement in the final mix.
- An offline source guide, audio receipts, pulse analysis, cadence checks, native detail strips and a local frame player support final review.
- The player measures its mono waveform at the source sample rate and averages the left and right channels. Loudness and true peak readings use the original mix.
- The Remotion kit and its project workflow remain available under `skills/cinetic`.

# Inside the Cinetic v3 launch film

[Watch with sound](https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.mp4) · [Change the ink](../jump) · [English captions](https://github.com/Leonxlnx/cinetic/blob/media/cinetic-v3-launch.en.vtt) · [Credits](https://github.com/Leonxlnx/cinetic/blob/media/cinetic-v3-launch.credits.md)

Watch the last zero in **1,200** at 00:27. It stays behind when the other digits leave. The zero becomes the **O** in *Or an explainer*, then the rim of the Sun as the Moon crosses it. Three scenes share a single shape.

The film uses [Cinetic Studio](../../skills/cinetic-studio/SKILL.md) with original motion design and silent selections from earlier projects. The [edit map](edit.json) identifies 67 changes in the picture and marks 27 windows for reading. The [contact list](contact.json) pairs 64 of the visual events with sounds. Frames start at zero and the end of each reading window is exclusive.

## Rehearse the words

In a checkout of this repository, run the following from the root with Python 3.10 or later. This step works without downloading the film.

```sh
python skills/cinetic-studio/scripts/review.py --plan examples/launch/edit.json --name "Cinetic v3" --fps 60 --seconds 60 --html --out out/timing
```

Open `out/timing/index.html` and play it once. Halfway through, can you tell a launch from a feature demo, an update and an explainer? Check the picture next. Reading times here measure when a whole phrase is visible. The start of a phrase can be legible much earlier, as it is when the prompt is typed.

To try the same timings in a subtitle editor, draft a WebVTT track of the 27 marked lines:

```sh
python skills/cinetic-studio/scripts/review.py --plan examples/launch/edit.json --fps 60 --seconds 60 --vtt out/launch-words.vtt
```

Watch how **Codex** and **Claude Code** overlap. Each has its own start, and they end together. This draft covers the words in the edit map, not the complete English captions linked above. Choose a fresh output name for another pass.

## Inspect six decisions

| Time | What to follow | How to try it in another film |
| --- | --- | --- |
| 00:03.33 | Earth takes the top left of a four-picture arrangement. The original four stay together as more rows enter. | Decide where the eye should land before adding a second image. Keep the action moving in every tile. |
| 00:14.17 | The word lands on frame 850. The ink spreads around the letters. | [Render the jump](../jump) at frames 224, 225 and 230. Compare each silhouette. |
| 00:19.87 | A river meets a line of type. The baseline follows its contour. | Animate an actual boundary from the design. Hold the camera still while the feature becomes clear. |
| 00:27.75 | The last zero starts reading as a letter. | Match the inner contour and the center. Check the in-between frames for a jump in weight. |
| 00:40.42 | Ice cracks, a burner flares and a neon tube hits water. The three panels become a strip above the waveform. | Give the sounds different positions. Listen without looking, then check whether the ear and eye agree. |
| 00:46.63 | The word `Coral` is complete. A wave of new ink travels through the same print. | Render two palettes at the same time and reveal the second through the first. Keep the type stationary. |

## Inspect the delivered frames

Save the [60-second MP4](https://github.com/Leonxlnx/cinetic/releases/download/v3.0.0/cinetic-v3-launch.mp4) as `cinetic-v3-launch.mp4` in the repository root. With [the tools installed](../../README.md#rendering-locally), run the command below and open `out/review/index.html`. Keep the movie in place so the review can play it.

```sh
python skills/cinetic-studio/scripts/review.py cinetic-v3-launch.mp4 --fps 60 --seconds 60 --size 1920x1080 --web --strict-cadence --launch --edit examples/launch/edit.json --cues examples/launch/contact.json --frame 214 850 1192 1665 2425 2550 2798 3479 --radius 4 --html --out out/review
```

Try a nearby frame on either side of a sound cue. A peak in a finished mix may belong to a different layer. Listen for the attack and follow the shape that caused it.

To build a new transition, start with [the effects guide](../../skills/cinetic-studio/references/effects.md). Music, voice, footage and brand artwork are separate from the reusable Studio folder.

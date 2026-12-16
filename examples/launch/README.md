# Inside the Cinetic v3 launch film

[Watch the film](https://raw.githubusercontent.com/Leonxlnx/cinetic/media/cinetic-v3-launch.mp4) · [Change a cover](../loop) · [Film credits](https://github.com/Leonxlnx/cinetic/blob/media/cinetic-v3-launch.credits.md)

The film opens on a car. One turn of the front wheel takes us to a vinyl record. What does that cut have to do with a coding agent? At seven seconds the brief appears, and we see the same cut come together.

The agent used the [Studio skill](../../skills/cinetic-studio/SKILL.md) with original illustration code, shaders, recordings and an edited music track. The example below lets you examine the delivered frames and hear what lands on them.

## Play the timing before you download the film

The [edit map](edit.json) lists 46 changes, including 23 lines of on-screen copy. With Python 3.10+ and a checkout of this repository, run this from the repository root.

```sh
python skills/cinetic-studio/scripts/review.py --plan examples/launch/edit.json --name "Cinetic v3" --fps 60 --seconds 60 --html --out out/timing
```

Open `out/timing/index.html`. The text of the brief stays put just long enough for the viewer to read it. At frames 567 and 590 the words “wheel” and “record” make space for the actual images.

## Read the cut

The [contact list](contact.json) marks 39 places where a visual event has an audible counterpart. Frame numbers start at zero. At 60 fps, frame 2,304 is 38.400 seconds into the film.

| Time | Look here | Try this in another film |
| --- | --- | --- |
| 00:12.45 | The two centers meet the same line at frame 747. The rotating images keep their speed as the divider closes. | Track one point on each object. Check their positions just before and after the cut. |
| 00:17.28 | A moving groove leaves the disc. A kick at frame 1,037 presses that curve onto a sleeve. | Use the same curve as a moving edge and the first line of the new drawing. |
| 00:27.70 | A scan crosses two Japanese signs. The arrows and landmarks stay still while the words change. | Mask a small piece of the picture. Hold everything the viewer uses for orientation. |
| 00:38.40 | The music stops. The needle, car vents, printed covers and bouncing ball carry the rhythm until frame 2,765. | Play the edit with just the effects. Can you hear the cuts with your eyes shut? |
| 00:51.10 | The code changes from `Bloom` to `Ripple` at frame 3,066. The label keeps turning while the artwork changes. | Draw two versions at the same time and reveal the new one through a moving mask. |
| 00:53.77 | The sleeve joins nine other moving shots. The loop they form closes into the Cinetic mark. | Build the ending from images the viewer has already seen. |

## Inspect the delivered frames

Save the [60-second MP4](https://github.com/Leonxlnx/cinetic/releases/download/v3.0.0/cinetic-v3-launch.mp4) as `cinetic-v3-launch.mp4` in the repository root. With [the tools installed](../../README.md#install-studio), run the following command and open `out/review/index.html`. Keep the film in the same place so the review can play it.

```sh
python skills/cinetic-studio/scripts/review.py cinetic-v3-launch.mp4 --fps 60 --seconds 60 --size 1920x1080 --web --launch --edit examples/launch/edit.json --cues examples/launch/contact.json --frame 747 1037 1662 2390 3066 3420 --radius 4 --html --out out/review
```

Find the first bounce at frame 2,592. Look at the approach, the shape on contact and the rebound. Listen for the short attack against the continuous surf. An audio peak can belong to a different layer, so compare with the picture before moving a sound.

For the next pass, [render one shot](../loop) or take a look at [the Studio effects](../../skills/cinetic-studio/references/effects.md).

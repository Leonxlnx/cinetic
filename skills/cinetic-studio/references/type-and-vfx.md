# Let type change the picture

Reach for this when directing a launch from a short brief or revising one that feels predictable. Make one difficult five-to-nine-second passage with its sound first. Test two different mechanisms. The one you can explain in the fewest words may take the most work.

## Start with the sentence

Write the result in everyday words. Circle the word that would change if the product failed. Decide where that word physically exists before, during and after the interaction. Choose three markedly different distances, even if the sequence lasts only seconds.

For a focus tool, for instance, a viewer might first see a wall of out-of-focus ticket numbers. A lens brings one name into print. The dot of an i becomes a sharp glint on a brass counter bell. The same letter returns as a small, unambiguous entry in the booked list. Show the real interaction and its precise result. Keep the visual analogy outside the normal UI.

Design the most memorable frame at full size. Then take the title off. Is there still a compelling image? Hide the image next. Could you recognize the idea from the typography alone? Bring them together so that each changes the other. If removing all the words would leave the edit unchanged, find a stronger role for them.

### Make it work in two dimensions

Start with black, white and one useful accent. Set the phrase in a sans family with distinctive proportions. Try a tight width against an expansive one. Let the moving shape reveal the idea before adding light, material or a camera. Read a small version with the color removed. A good test is whether the eye arrives at the right character one instant before it changes.

For example, show an intimidating numeral with a triangular opening. Label two sides inside the strokes. Push through the opening, copy the exact triangle and rearrange those pieces to reveal the missing length. Bring the answer back into the original shape. The opening, puzzle, movement and payoff use the same lines. A new location, chrome surface or particle pass would have to earn its way into that sequence.

For a variable sans, find an anchor inside the changing word. Pick the junction of two strokes or a particular dot. At every sample, shape the full line using the current width and weight, measure that point, then translate by the difference to its intended position. Keep a stable baseline during the read. Use the font’s actual axes to preserve joins, stem widths and counters. Check the entire motion for a closing counter or colliding neighbor.

### Give each phrase a different job

- **Open on a fragment.** Show a material, reflected character or edge in motion before readers can see the whole line. Start with a close shot that rewards inspection. Flip the interpretation within the first couple of seconds.
- **Carry the thought.** Move one typographic unit to a new setting. A matching baseline may survive a change from condensed to extended. A crossbar can persist across a radical change in scale. Keep one recognizable feature through the transition.
- **Demonstrate.** Let the input change a word's physical behavior. A range selector might draw ink out of the selected region. A time control might move real shadows through a phrase. Qualify metaphors by returning to the exact product result.
- **Resolve.** Revisit the opening detail at a new distance, now that the viewer can understand it. Use a short line, the actual mark and a confident musical finish. Avoid a run of synonymous taglines.

Sketch these as pictures with a compositional difference. A quiet line can follow a huge cropped letter. Two successive extruded words with the same camera usually spend the surprise twice.

## Build a sequence of causes

Before drawing a transition, specify the feature both pictures share, what moves across it, and which part is hidden at the instant of substitution. Pick a method based on what actually changes.

| Desired event | How to build it | What makes it convincing |
| --- | --- | --- |
| Letters become the place being described | Keep one live image running through a text matte. Enlarge the matte until a chosen stroke fills frame, or flip foreground and background on a beat. Put the same lettering onto a physical surface in the next shot. | Register the surviving edge. Carry the motion of the image across the cut. Let moving foreground objects cross in front of the physical type. |
| A subject steps out of a title | Prepare a background with the subject removed, a foreground with fine alpha and an intermediate text plane. Change the stacking order under a moving selection edge. | Treat fine hair, transparent edges and color spill separately. Add contact light to the subject as the bright face passes behind it. |
| A spatial image comes into existence | Animate a threshold through world depth, focus, exposure, strain, time or another measured variable. Sample the driver at each surface. Mix the two representations locally across a narrow, softened frontier. | Adjacent surfaces at different depths change at different times. Keep the final texture registered throughout. Add direction and falloff to the moving edge. |
| A physical word comes free | Extract the letter paths. Use their actual shape for printable faces, a projected shadow or geometry. For depth, tessellate the front and back faces with holes, sweep sidewalls along contours and round the corners at a real scale. Animate with constraints rather than a stack of flat duplicates. | At grazing angles show a real side, changing reflection, occlusion and a shadow that separates from the object. Preserve counters, stroke balance and the baseline on the readable frame. |
| A number changes the whole image | Let the actual count, source pixels or musical events drive the graphic. Keep a reproducible mapping from each sample to its final position. Reveal an intermediate state with a strong silhouette. | The picture being measured stays recognizable. A few samples can be followed all the way to their destinations. The resulting chart or control has the correct values. |
| A page crosses into the world | Match four or more corners of the final layout to a photographed or modeled plane. Follow that transform each frame. Replace the flat display once its boundaries align. | Let illumination, perspective, foreground occlusion and motion continue across the cut. Hard-cut if the registration is good. Check at handset size. |
| A sentence hits like percussion | Compose the final phrase as a poster. Rebuild the previous lines from portions of that typesetting. Reveal words in meaning groups, carry one word through the cut and let the rest of the layout snap around it. | Give the full thought a readable landing. Use the strong beat for the most consequential change and subdivisions for small motion. Let a quiet phrase follow the dense one. |

For a VFX-led launch, design several scales of invention. One may change the whole world, one the behavior of a word, one the feel of a tiny control. Save a genuine surprise for the section after the first product demo. A refined material has structure at every camera distance. Assign broad forms, secondary detail and fine texture to separate passes.

### Time the entrance, alteration and consequence

Here is one timing study for a **single** transition at 60 fps. Adjust it to the stresses of the language, duration of the read and shape of the music.

| Frame | Eye and picture | Sound |
| --- | --- | --- |
| 0–25 | A short word is already readable. The next image is visible only in its highlights. | An anticipatory sound begins quietly. |
| 26–39 | The highlights spread along the physical edge. A matte now reveals moving detail within the letters. | A short texture takes over from the previous room. |
| 40–47 | Move the lens through a stroke. Let one sharp anchor survive while nearby foreground texture travels furthest. | The middle of the sweep coincides with peak image speed. |
| 48 | Exchange figure and ground. The camera, image and matched feature agree across the cut. | One dry contact on the beat. |
| 49–79 | The material behind the type has become the new setting. Its reflection arrives slightly later than its direct light when the reflecting surface is still moving. | The new room answers. Leave space for that answer. |
| 80–140 | Give the viewer time to read the new state. Carry low-amplitude physical motion into the next action. | The score returns or resolves. |

When the camera goes fast, measure projected movement in pixels per frame at the largest edge. Spend extra exposure samples there. Render the outgoing and incoming states separately with the shutter clamped to their shots. Align apparent scale, heading and velocity at the boundary. A cut into a much wider view can also be the point of the edit. Preserve the word, the color relationship or the position that makes it understandable.

## Work with the real outlines

The optional `scripts/lettering.py` uses Skia and HarfBuzz. Use Python 3.10+, `skia-python`, `uharfbuzz` and NumPy. Add the absolute scripts directory to your path as in [Tools](tools.md). Use one horizontal script and direction per run. These examples keep the font's kerning and shaping, even when letters leave their resting positions.

```python
from lettering import shape
import stage as st
import skia as sk

title = shape("fonts/Display.ttf", "OPEN SOON", tracking=-.01)
run = title.place(228, 960, 540, align=.5, center_ink=True)
word = run.select("SOON")
first_o = run.select("O", 1)             # occurrences start at zero
window = first_o.opening(aspect=16/9)     # compute once
finish = 1.06 * window.cover(1920, 1080)
center = window.center
mark = first_o.trace(.14, .23, contour=0)
assert run.fits((0, 0, 1920, 1080), inset=40)
```

**Take apart a line.** `run.clusters` contains the visible pieces in drawing order. Each has `.text`, a source string index `.start`, a path already in place, ink bounds, baseline and advance. Ligatures and combining marks stay together. For a common stroke effect, draw the complete line once before switching to individual elements. If a desired break splits a ligature, choose a different break or deliberately reshape the whole line with `features={"liga": False}`. Keep scripts that need joining together. Use a proper text layout engine for paragraphs, mixed direction or fallback.

**Put the spotlight on a physical edge.** Use `piece.trace(start, stop, contour=i)` as a stroked path to move a short glint around one outline. The arguments are fractions of distance. Pick the contour by inspecting the outline and `piece.perimeters`. Break a wrap into two strokes. The outline includes both sides of the glyph. Draw an actual centerline for a pen or flexible neon tube. Illuminate nearby surfaces with the same position and intensity as the highlight.

**Move through an opening.** A typographic counter is the enclosed space in a letter. For an asymmetric letter pass a point inside it, for example `letter.opening(seed=letter.anchor(.5, .28))` for the upper bowl of some eights. Use the actual shape. A C opens to the exterior, and this measurement should fail. A narrow or heavily beveled letter may need more clearance.

```python
def draw_transition(canvas, t, paint):
    p = st.travel(t, .35, 1.3)
    scale = st.zoom(1, finish, p)
    focus = st.arc(p, center, (1060, 494), (960, 540))
    camera = st.Pose.focus(center, focus, scale)
    canvas.save()
    canvas.translate(camera.x, camera.y)
    canvas.scale(camera.scale, camera.scale)
    canvas.drawPath(run.path, paint)
    canvas.restore()
```

Run the new scene underneath this graphic shot. This example computes an unrotated window in a flat outline. For a camera entering **3D type**, use it to start the move, then project the corners against both faces, bevels and interior sidewalls in the renderer. Check the nearest shutter sample. Thick sidewalls can occlude the picture after the front has gone.

## Give an outline real thickness

For bevels, contact shadows, liquid adhering to a stroke or a camera looking along a sidewall, turn the **actual outlines** into a signed distance field. Each sample stores distance to the nearest visible edge in drawing units. Inside the ink is negative. Overlapping fills are resolved first, so there is no seam where a script joins. Keep narrow strokes several samples wide and build the field **once**. This optional step needs SciPy as well as the lettering dependencies.

```python
# Reuse the positioned O above. All lengths are in the same units as that path.
relief = first_o.field(resolution=640)
x, y = window.center
assert relief.at(x, y) > 0
assert relief.solid(x, y, 0, depth=26, bevel=2) > 0
```

Use `lettering.field(filled_skia_path)` for custom outlines. `relief.at(x, y)` and `relief.solid(x, y, z, depth, bevel)` accept NumPy coordinates. The faces are at ±depth/2. Keep the bevel smaller than the thinnest half stroke. Beyond the padded field, distances guide the ray conservatively toward the box. Recheck delicate outlines and subpixel glints at the actual camera distance.

**On the GPU** upload `relief.data` as one R32F texture of size (columns, rows), linearly filtered, clamped to edges, without mipmaps. Row zero corresponds to the top of the original path. Insert `lettering.INK_GLSL` after the version declaration. Pass `relief.xywh` as a vec4. A local point uses x right, y down, z outward.

```glsl
uniform sampler2D letters;
uniform vec4 fieldRect;
float letterSurface(vec3 localPoint) {
    float d = inkDistance(letters, fieldRect, localPoint.xy);
    return inkSolid(d, localPoint.z, 26.0, 2.0);
}
```

Intersect this field in a bounded volume. Step by a fraction of positive distance. Check convergence at grazing angles. Compute normals from neighboring distances, starting with offsets around one field texel. Transform the ray into the moving object's coordinates and rotate the normal back into world space. Keep scale uniform or reduce the step by the smallest axis scale.

- **Cut the same word into the ground.** For a surface with negative interior, subtract the larger letter volume using `max(ground, -cutter)`. Animate the smaller positive letter through the opening. Show the contact gap closing, a short shadow under the raised face and a reflection of the edge in its seat.
- **Make it carry a signal.** Delay a moving front by distance from the stroke instead of fading every pixel together. Carry some of the emitted light onto crossing objects. As the wave dies, let the local surface finish reappear.
- **Let the camera prove the depth.** Compare a face-on read, a grazing highlight on a real bevel and a view through the counter. Keep one edge registered during the handoff. Inspect the sides of the glyphs at maximum shutter speed.

## Review the spell

Watch three ways. On a phone, can you repeat the thought and say what the tool changed? At normal speed, which three instants would you replay, and which two seconds would you remove? Frame by frame, where does the illusion break?

- Inspect the last visible pixel of each matte, the first clean frame after a wipe, fast foreground occlusion and the moment of contact. Slightly extend a reflection or environment beyond every camera extreme.
- Check accent marks, punctuation, ligatures and neighboring strokes **after** chroma subsampling and phone scaling. A 3 px gap in a master can be well below one screen pixel. Change local spacing or type weight while preserving the apparent center.
- Assess colors from the actual signal and a properly tagged decode. An approximate YUV-to-RGB conversion can change the last few levels. Verify a flat patch before shifting the artwork.
- Compare alternatives at matched loudness. Listen for the handoff from anticipation to impact and resonance. For a fast asymmetric action, peak compression can occur between frames. Compare the projected motion on both sides of contact with the recorded attack before changing timing.
- Watch a complete cut again after the strongest effect is in. Raise the quality of the ordinary moments that surround it. Retire a motion that has already made its point.

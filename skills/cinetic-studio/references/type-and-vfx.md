# Visual effects and type

A strong effect can make the product easier to understand. It can show what survived a change, uncover a useful detail or make a relationship visible. Start with a real control, subject or result and end on a different usable state. Describe both pictures before choosing a technique. If you have an idea for a spectacular transition and cannot name either state yet, save it for another project.

## Decide where the eye goes

Take the last clear frame of the outgoing action and the first readable frame of the next. Mark the detail the viewer follows on both. Draw a line between them. The destination can be exactly the same point. Use a second witness to preserve orientation, like the end of a selection and one peak inside it. In 3D, project the witnesses through both cameras. Check the center of the shutter and the most oblique view.

- **Close match.** Hold the location, make a decisive scale or material change, and let the incoming detail continue the move. A visible change of texture can be enough to describe the operation.
- **Long trip.** Lead with a real edge or pointer, accelerate through the unimportant part of the frame and slow into a crisp answer. Let the audience see the approach and the outcome. Cut travel time before sacrificing either.
- **Concealed join.** Send a foreground object or real panel edge through both shots. Project its leading edge continuously. Exchange the hidden layer once. Keep moving highlights and shadows attached to the right surfaces.
- **Instant cut.** If the two frames already match, compare a direct cut on the recorded attack. Try it one frame sooner. A full-screen flash can destroy the point of reference.

For a launch, design the strongest transformations first. Each should produce something the next shot needs. Let smaller transitions and sharp, quiet cuts vary the rhythm between them. For a walkthrough, give the real interaction and its outcome the most time. The rest of the film needs variety in distance, speed and density. Avoid repeatedly tilting the same floating surface or passing through the same graphic shape.

## Choose a technique that explains the action

| Situation | Construct the shot | Check the illusion |
| --- | --- | --- |
| A small selection now belongs to a much larger project | Hold one internal feature still. Reveal the parent view by moving the camera. Let neighboring items take their real positions at slightly different times. | Does the feature still belong to exactly the same item? Do its neighbors mean something? |
| Several options need to be understood as a set | Establish the first option in context. Replace just the changing region in a short rhythm. Slow down on the selected item. | Can you identify the alternatives as variations on one decision without reading every label? |
| A calculation changes one region | Use the computed mask, difference field, luma or signed distance to order the reveal. Allow a few cells of uncertainty at its edge. | Protected pixels stay unchanged and the treatment leaves as soon as the result is visible. |
| A choice changes a physical surface | Keep mesh and camera fixed as material responds to the selected value. Cut from the working view to the same part in studio light. | Check the same seam across both renderers, including normals, shadow and reflected contacts. |
| Something crosses an interface boundary | Measure geometry in both spaces. Parent the object once and change coordinate systems behind an actual occlusion or along an identifiable contour. | A bezel can cover an edge. A transition cannot explain an extra copy or a sudden change in velocity. |
| The product edits time or sound | Show the edit where it is audible. Let the incoming sound lead the picture by a few frames when it helps recognition. | Follow the playhead against the actual edited audio, including any rate change and the first transient. |

An effect can be extremely short. A useful experiment at 60 fps is to spend frames 0–5 on the first physical response, 6–13 on a compact transfer, 14–23 resolving the last moving edge, and the next beat on the result. A sustained camera move might take the whole bar. Try a faster and slower version with identical endpoints. Preserve an easy read on entry and exit. Layer the effect inside the product, using the product's colors and true geometry. Keep every other part of the shot quiet enough to show the change.

## Worked shot · put a real take on a timeline

The following example connects a close waveform to a position in an arrangement. It needs the scripts directory on the Python path as in [Working commands](tools.md), plus NumPy and Skia. Supply actual mono samples from the take being heard. The example uses a measured transient as an anchor. Set the destination from the real project.

```python
import numpy as np
import skia as sk
import stage as st

def waveform(samples, transient, columns=720):
    signal = np.asarray(samples, dtype=np.float32)
    assert signal.ndim == 1 and len(signal) >= columns and np.isfinite(signal).all()
    assert 0 <= transient < len(signal)
    edges = np.linspace(0, len(signal), columns + 1, dtype=int)
    gain = 90 / max(1e-6, float(abs(signal).max()))
    body = sk.Path()
    for x, (a, b) in enumerate(zip(edges, edges[1:])):
        block = signal[a:b]
        top = -max(0, float(block.max())) * gain
        base = -min(0, float(block.min())) * gain
        body.addRect(sk.Rect.MakeLTRB(x, top - .5, x + 1, base + .5))
    focus = (columns * transient / len(signal), 0)
    return body, focus
```

**Pin the transient.** Render the editor under the waveform at its destination. Keep the same playhead sample visible. During the move, reveal other tracks from the editor's actual background. When the shot finishes, the placed clip can replace this layer with zero positional jump. Advance playback using the same sample clock. An early sound from the next part can suggest the wider composition just before it appears.

```python
def clip_pose(t, focus):
    p = st.travel(t, .35, 1.05)
    target = st.arc(p, (960, 540), (1040, 512), (1160, 398))
    return st.Pose.focus(focus, target, st.zoom(3.2, .60, p))

def draw_transition(canvas, t, paint, body, focus):
    camera = clip_pose(t, focus)
    canvas.save()
    canvas.translate(camera.x, camera.y)
    canvas.scale(camera.scale, camera.scale)
    canvas.drawPath(body, paint)
    canvas.restore()
```

**A local reveal if the operation calls for it.** Suppose a second pass in a spectral editor unmasks a sound. Use the actual selection's antialiased alpha and a timing field from the pass. Order the response by the sweep of the playhead from the selected transient. Keep the time ordering stable between shutter samples. Precompute this on a tightly cropped region in local coordinates.

```python
def spectral_gate(selection, transient_x):
    y, x = np.indices(selection.shape)
    distance = np.abs(x - transient_x)
    gate = st.reveal_mask(selection, distance, cell=(4, 3), jitter=.08, seed=18)
    return lambda t: gate(st.phase(t, .1, .3), feather=.18)
```

This returns float32 coverage in [0,1]. It starts at zero and resolves to the exact original selection, even along its translucent edges. Apply it once to the replacement layer in the compositing space. For straight, opaque linear RGB use `before + alpha[..., None] * (after - before)`. For a softened edge with premultiplied layers, take care to avoid multiplying the same alpha twice. Keep the normal editor visible outside the selection at every instant. Scale the local cell to the source texture. At native density try a few pixels. With `cell=1` and `jitter=0` the same method follows a continuous physical field. A short regional treatment is sufficient. Leave it out if the unadorned cut works better.

## Active typography

Set up a precise exchange. Shape the parts of a sentence independently when a moving picture will occupy one word’s position. Position groups by their visible bounds on one baseline. Preserve kerning inside each. Expand the gap before inserting the result. Exchange on a musical attack without blending the old word through the image. Keep the existing tracking of both neighbors. Seat the new image and let the next detail start during its tail. A second approach is to let material occlude a word, then reveal a different word under the same edge. Compare both approaches at the same size. See [the layout functions](tools.md#choreograph-a-line-and-a-change-of-shape).

A single point of focus can carry several changes. Consider a printed dash that becomes a cut line and finally part of a word in the next shot. Keep the line bonded to its parent during rotation, and exchange before its minimum projected size becomes a flickering hairline. Alternatively, hold the words still and change what is visible through an aperture in the photograph. Use a single strong decision per read. Leave time to absorb the sentence after it becomes clear.

## Type that helps

Check the shot with editorial copy hidden. Which idea, if any, is missing? Answer it in as few words as possible, in a regular or medium sans that matches the actual product. A single line centered on the ink, enough contrast and room to breathe are a good start. At 1080p, try 50–78 px for new copy. For small labels, measure the original control including weight, tracking, radii, glyphs and icon strokes. Frame the important label legibly from the start. Keep a familiar landmark. Give any new camera move a reason beyond making the text bigger.

When a value changes, fix its point of alignment. For a timecode, test the widest value, the separators and the instant a digit rolls. For a typed search, reveal a few final characters at a plausible pace, preserve the caret width and show what the search brings back. When a selection changes, respect which letters are highlighted and how long it takes the host interface to respond. Let secondary type move with its parent. A word can remain perfectly still while the world around it changes.

Avoid big left-aligned two-line headlines, condensed or heavy poster lettering, doubled shadows, outline trains, RGB offsets, chromatic echoes and giant 3D numerals. Keep the product's mark intact. Do not invent a keyboard or oversized icon for a shortcut the viewer already sees in context. Match the precise platform, app version and available controls. Compare the rendered proof against primary imagery at equal scale.

Use `lettering.caption` for a centered line of new copy. Compare weakly classified faces with `lettering.py --specimen`. Static width and weight metadata can lie. The caption helper also looks at visible stems when an H exists. Its measurements are warning signs, never an aesthetic verdict. For the product's native text use `lettering.shape` and the real baseline. Shape the entire run before exposing individual pieces. `run.select("word")` preserves its exact location. `run.clusters` groups combining marks and ligatures. For joined scripts keep the connected regions together. Use a full layout engine for mixed directions or fallback. Recheck the resolved font in the final picture.

## Specialist geometry

When there is a real photographed aperture, molded inset or bespoke piece of hardware, useful geometry can begin with a filled vector path. The optional helper `lettering.field(path, resolution=640)` needs SciPy. It resolves overlaps, then stores signed distance to the visible boundary in local drawing units. Inside is negative. Calculate it once. Keep several samples across a fine edge. Check the sign in openings and outside the footprint. `field.at(x,y)` and `field.solid(x,y,z,depth,bevel)` work with NumPy coordinates. Keep the bevel smaller than the thinnest half stroke. Check that the part fits its housing throughout the motion.

For a ray marcher, upload `field.data` as a linearly filtered R32F texture clamped to edges without mipmaps. Row zero corresponds to the top of the original path. Insert `lettering.INK_GLSL` after the version declaration. Pass `field.xywh` as the rectangle. Restore normals from neighboring distances, starting with offsets around one field texel. Transform the ray into the moving object's coordinates and rotate the normal back into world space. Keep scale uniform or reduce the step by the smallest axis scale.

```glsl
uniform sampler2D profileMap;
uniform vec4 profileRect;
float panelSurface(vec3 localPoint) {
    float d = inkDistance(profileMap, profileRect, localPoint.xy);
    return inkSolid(d, localPoint.z, 3.0, 0.4);
}
```

For an explicit lettering or logo construction brief, `Ink.trace(a,b,contour=i)` returns part of the selected outline by arc length. `perimeters` gives each contour's length. `Ink.opening(seed,aspect=16/9)` estimates clearance inside an enclosed region. Check the actual sidewalls, angle and bevel in the renderer. These are geometry utilities. A normal launch film rarely needs a camera flying through a letter.

## Sign off on movement

Watch on a phone without sound. Can you point to what changed in each short passage? Repeat with sound. Note the moments when something seems to happen exactly when it should. For the least convincing shot, compare the direct cut and the most ambitious treatment at equal volume. Inspect a frame on each side and a moving strip through the peak velocity. Check fine lines, color fringing, double images, text clarity, light continuity and exposure. An effect earns its place when the action reads more clearly or the result becomes extraordinary.

# Directing from the product

Use the real action to make choices when the brief consists of a brand and an adjective. Start with one sentence a viewer could repeat after seeing the film. Draw or render the evidence for that sentence before the title. If the picture needs an explanatory paragraph, simplify the task.

## Find a move nobody else would need

Examine what the control does to matter, time, information or perception. Make three treatments whose strongest moments are genuinely different.

| Product behavior | Physical or visual question | A way to prove it |
| --- | --- | --- |
| Separates a voice from noise | What would it feel like if sound had depth? | Let one voice continue while the room folds away at the switch. Restore the room briefly for comparison. |
| Connects two states | What one thing survives the change? | Match an object across two frames. Drag the real connection, set the transition and run it. Let the moving object escape the prototype into its own world. |
| Repeats an operation | What happens differently on the next pass? | Reveal a subtle wrong result. Show one real test, a correction and the same view succeeding. |
| Makes a route explorable | How can a finger-sized mark feel as tall as the climb? | Reuse the same route coordinates on the small map and in 3D terrain. Press Play and follow the ascent. |
| Gives time back | What can the person finally do? | Start with two tangible plans competing for one hour. Reposition a real entry and return to both plans completed. |
| Sequences music | Can a viewer feel a changing loop before they understand it? | A single event list drives the software, moving instrument, samples and any editable notes. A shorter row comes back against a longer one at a new position. |

These are questions to adapt. If you have just made a film with one of these structures, choose another form. Good alternatives include a single uninterrupted physical demonstration, two views of a test that finally line up, a type-led exchange, or a single object accumulating permanent changes. Set a high bar for keeping each shot. If removing one changes nothing, return its time to the action and payoff.

**Make taste concrete.** A request for something smooth could call for a long lens, continuous arcs and dry responses at contact. Something energetic could use sudden scale changes, short bursts of type and a rhythmic interruption before a quiet landing. A luxurious product might need almost no copy, very large shapes, clean black levels, a moving strip of light and a precise mechanical close. Commit to choices that can be inspected in frames.

## Four tests before a long render

1. **Three pictures.** Compare an establishing shot, a functional macro and the big result at thumbnail size. Cover the logo. The effect should belong to the job. The pictures need clearly different scale, density or perspective. Place the editorial copy where the subject leaves space. Try a second crop that changes where the eye enters.
2. **The decisive second.** Export from the approach through the first new state. Check the last untouched frame, contact, first response and settled frame at 360 px wide. Keep labels readable even with the pointer down. Make sure a photographed control has not survived underneath its animated twin. Compare the smallest and largest framing against the reference UI.
3. **The impossible handoff.** Render the two sides with a shared anchor, then test the join with the most oblique camera. Watch at normal speed and quarter speed. A frame-perfect match can still kick if the speed or rotation changes sharply. Inspect three frames on either side. If the subject changes shape, preserve a recognizable contour or an internal feature while it transforms.
4. **The loudest moment.** Put the main contact against the isolated recording, then restore music. Is it audible in both? If the mix is busy, take something away. A mounting mechanism deserves a heavier seat than a hover. Leave some movements entirely visual.

For each weak test, change one substantial thing such as the object, lens, choreography, composition or sound perspective. Compare both versions against the same question. Pretty grading cannot repair an unclear action.

## Build from accurate material

**UI.** Start with a surface you can legitimately use. Measure the live geometry or first-party screenshot at its original dimensions, including pixel ratio. Record the normal, selected, pressed and resulting states. Keep an unscaled copy of the visual source. Animate each control in its own local coordinates. For a rotated device, put the entire interface on the same textured plane before projection. A pin that tracks the center but misses the top edge means a scale or projection is wrong. If you need a close-up beyond source resolution, rebuild those glyphs and strokes at final size and compare an overlay. Keep the genuine order, spacing and text of settings. A simplified crop can be faithful with only the minimum context needed to orient someone.

**Type.** Choose sans serif for every run. Compare two weights at real size before adding motion. Inspect the resolved glyphs, especially fallback punctuation and mono labels. Test the widest actual string, including a changing value. Measure glyphs with the production font. Reserve the bounds for every digit or use tabular figures. Check punctuation, leading, baseline, optical centering, overshoot on curves and a few pixels of mask padding for antialiasing. Keep a cursor off the last important word by aiming at open space within the control. If a pan must crop a line, move through that edge decisively. Avoid parking on half a word.

**Check the whole path.** For every visible frame, project the four corners of each important label through its actual parent and camera. Include the first frame of a moving mask and its last edge. Inspect the smallest clearance to the trim. An upright title can be perfectly centered at rest and lose half its first letter while entering. If a dot, pointer or ball passes through a word, render a mask of the actual letters. Measure the distance from the moving center to the nearest ink minus the object’s radius. Sample through the shutter. A negative gap means an overlap, which may be desired at contact. Delaying the appearance until clear can preserve a bold crop better than shrinking everything.

**Physical products.** Look for a manufacturer media kit or public product viewer with usable 3D geometry. Check axes, scale, hinge pivots, UV orientation, normal direction, front and back faces and where two parts actually meet. Give rigid bodies a shared parent. A contact shadow should narrow as the gap closes. Let the reflected environment establish the location. A long soft highlight can describe curvature better than a bright outline. Check dark silhouettes against both black and white. Clamp dot products before fractional powers and inspect finite colors before every bloom or mipmap pass.

**Procedural surfaces.** Anchor textures in material coordinates. Vary density and orientation within a coherent physical system. Use broad shape first, then material response, then the small detail visible at delivery size. Thin fibers should follow the surface and catch grazing light at the rim. Terrain needs real occlusion, scale falloff and atmospheric perspective. Paper benefits from slight thickness and shadows where creases lift. Give reflective liquid a source to mirror. Use separate focus planes and avoid smearing the point of contact.

**Use more than one sense.** Sound can demonstrate an invisible change. Put a close, recognizable environment before the control moves, keep one quiet mechanical contact, then selectively remove the masking sound. Let the recovered detail enter in its own space. For a tool that makes music, play the pictured sequence and change the audible loop exactly when its steps change. Test it against the bed and again in isolation. If a listener cannot hear a change, carve a small opening in the arrangement first.

## Solve continuity numerically

Represent a mark by two local points, for example the center of a knob and a point at twelve o’clock on its rim. Project both to the image. Give the incoming object two equivalent anchors. Matching both fixes the position, scale and orientation of a flat handoff. For 3D, set the camera and pose, then compare the projected coordinates of several recognizable details.

- Match the essential silhouette first. Check centers and apparent radii before matching shading.
- If two curved shapes seem to slip at a cut, sample boundary points at corresponding angles or distances along the outline. Match the entire bend and examine the largest residual. Fitting a few corners can miss the middle of the curve. Keep rigid products rigid. Use the camera, crop or a shift in the reflected environment for the remaining work.
- Evaluate the same anchors two frames earlier and later. Compare displacement direction, speed and angular velocity. Smooth the tangent if one side brakes or accelerates unexpectedly.
- When switching parents, use the inverse of the new parent to express the old world pose locally. Apply the new parent exactly once. Rotate and scale the parent in a test. Identity transforms can hide double transforms.
- A shutter crossing a hard cut blends unrelated objects for one frame. Select the shot by integer frame. Subsample movement only within it. On a continuous match, let the incoming trajectory extend half a shutter before the boundary. Holding that pose for half the samples can give one frame of unnaturally sharp detail. Either simulate that extra time or open the shutter on the cut.

For a flight into a phone screen, compare one point in world space, on the glass and in the final picture. Give the map or canvas a moving, off-axis projection matching the visible part of the display. Render that region at its projected pixel density. The point should keep its position and direction when the glass leaves. For an effect made of particles, save a few actual particle positions from the simulation. Use these to steer a close pass, then let the camera rise and reveal what they are making.

**Force a meaningful A/B decision.** Ask one question and keep timing, framing and music consistent where possible. Can you tell that contact reverses the object? Compare a frontal view to an angle that shows the surface deflecting and the object compressing. Turn off the impact sound. Check that the gap closes once, the outgoing spin is credible and the object never returns to the surface during follow-through. For a walking or running character, compare each planted point against the ground through the camera. Intentional overlap, stance and lift should differ on near and far limbs.

**A one-pixel detail can ruin a move.** A thin wire, spoke or hairline repeated at discrete positions can look like several separate objects. Measure the speed of the fastest visible edge in final pixels per frame. Multiply by the open fraction of the shutter. If that path is 36 pixels, four exposures are nine pixels apart. Test enough samples for a 1–2 px gap on fine edges. Compare against a shorter exposure and a less aggressive move. Sample only moving layers when expensive, with correct premultiplied alpha, occlusion and changing light. Never average labels across a state change. For shimmer, stack the same native horizontal pixel row from successive frames. A continuous trace should follow the predicted movement. Isolated bright specks, stair steps or alternating lines deserve a 1:1 inspection.

**Worked timing at 60 fps.** An audio editor needs to rescue one word. The cursor reaches the waveform at f28, presses at f31, selects through f55 and releases at f57. Keep one selected peak under the eye during a 4× camera move from f48 to f94. The selection becomes a pair of editing handles. At f110, remove the noise. Return to the original clip from f129 to f168. Repeat the same word so the change can be heard. Derive clicks and markers from those frame numbers. Adjust for the actual product, music and copy.

## Diagnose the weak frame

| Symptom | First thing to test | A concrete fix |
| --- | --- | --- |
| Blurry isolated switch, knob seems to float | Hide all glow and motion blur. Stop at both extremes. | Seat the thumb, constrain travel to the track, restore a narrow contact shadow and one directional reflection. |
| A busy spinning device feels cheap | Squint at a 360 px proof. Can you see what is moving? | Replace competing rings with one calibrated scale and a single changing value or hand. Fit the full silhouette for the read. |
| The hero effect becomes wallpaper | Compare frames three seconds apart with copy hidden. | Make the material change meaning. A noisy street can become a frequency display using the same geometry. Leave when the transformation is complete. |
| A polished interface feels fabricated | Compare against the actual idle and selected states. | Restore the specific row names, spacing, icon paths and target response. Remove invented chrome. |
| One-frame kick at a handoff | Overlay the two poses and compare projected anchors. | Correct the parent, velocity or lens. Match light direction as well as coordinates. |
| Sparkling bevels, rippling fine lines | Disable bloom and inspect the native frame, then a short encode. | Use filtered normals, mipmaps, slightly higher roughness on high curvature, or extra spatial samples. |
| Hot dots only on the edge of a product | Under multisample antialiasing compare the pixel center to the samples the triangle covers. | With GLSL try `centroid` interpolation of positions, normals and UVs on that surface. Renormalize before lighting. Inspect the same pixels again before increasing bloom. |
| A label vanishes where a meter passes | Compare the contrast inside the glyph over the complete exposure. | Finish sampling the moving fill, then composite stationary lettering using a mask derived from the resulting light and dark portions. Check the boundary on the intermediate frames. |
| Bright square inside a soft field | Check the shader before averaging, blur and tonemapping. | Look for a negative base with a fractional power, division by zero or a zero vector being normalized. Guard and re-render the exact interval. |
| Great beat, late effect | Check the recorded attack inside the take and filter delay. | Retain lead-in, align the attack, check reverse and speed edits, audition in the full mix. |
| Minutes to produce a few frames | Measure wall time and thread time by operation. | Cache static textures and shaped text, bound blur layers, move an expensive repeated texture into a material shader, stream pictures to the encoder. |

A successful review can also leave a shot alone. Record which details worked so later fixes preserve them.

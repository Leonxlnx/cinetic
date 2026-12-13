---
name: cinetic-studio
description: Direct, animate, score and deliver original launch films, motion graphics, app and product videos, UI demos, kinetic typography and VFX. Use to develop a fictional brand, launch a real product, interpret motion references, improve a cut or check a finished master. Works from a short brief without a reference video.
license: MIT
---

# Cinetic Studio

Make the playable film when asked for a film. Decide what the viewer will remember and design the moment that makes it true. Treat the first pass as a test. Keep the edit, assets and build reproducible outside this folder.

## Choose a treatment

Read the brief for the audience, promise, length, format, destination, sound, restrictions and anything already approved. If open, start at 45 seconds, 1920 × 1080, 60 progressive frames per second with sound. Compose vertically from the start for portrait delivery. Use the actual frame rate for every timing decision.

- **Launch, ad, showcase, motion design, open creative brief.** Read [Direct a launch](references/launch.md) first. Begin with a striking change the product makes possible. Let imagery, type, material and sound tell the story. Put a small number of unambiguous product details where they prove something. A beautiful result can be the main character. A sequence of magnified clicks still needs a visual idea.
- **Walkthrough or explicit UI demonstration.** Read [Direct from the product](references/directing.md). Follow one project through enough real capabilities to answer the brief. Preserve sequence and state. Make the outcome worth seeing. If the user asks for a single feature, use that scope.
- **Fictional product.** Write one promise that could be demonstrated, its limitations, the origin of its mark and a short description of the material it changes. Design the mark, typography, controls and output together. Establish the rules once, obey them throughout and label the concept in the handoff.
- **Existing edit or motion review.** Preserve the approved work. Watch before recommending changes. Give timecodes, the perceptual problem and a proposed repair. Make changes when asked. Verify them in the decoded export.

For real products check primary documentation, actual assets, the current interface and the states around each depicted interaction. Verify factual claims, names and availability. Use approved captures or a measured reconstruction with original, safe example content. Keep accounts, secrets and personal information out of frame. Separate artistic visualizations from actual product functions. Record sources, rights, edits and any reconstruction in the project.

**Typography.** Use sans serif throughout unless the user specifically directs otherwise. Match the product. Check the actual outlines of titles, labels, code, figures, punctuation and fallbacks. For new copy start with regular or medium weight, roughly 50–78 px at 1080p, optical centering, a single concise line and generous margins. Keep the real UI hierarchy. Use a genuine brand symbol when the wordmark conflicts. Preserve the official art. Avoid heavy or condensed posters, huge stacked lines, far-left slogans, handwritten lettering, serif faces, giant numerals, color splits, decorative extrusion and trails of copies.

## Study motion before choosing shots

If given references, separate the admired clips from examples of what to avoid. Inventory the actual filenames and rates. Read [the reference method](references/launch.md#read-a-transition). Watch at speed with sound, then mute and step through the most important changes at native frame cadence. Log the last readable pose, anticipation, transfer, first clear new detail, moving tail and strongest sound. Check whether a clever change was a straight cut. Keep private reference frames and audio out of the film and public files.

Without a reference, derive three proposals from the product. Try one led by a material, one by typography with an active image and one by the finished result shown in a new setting. Sketch an opening, the hardest change and the last frame for each. Compare by specificity, readability, surprise, motion potential and what will remain memorable on mute. Choose or combine the strongest. Avoid a fixed sequence of headings, interactions and logos.

For a series, record the opening, change of medium, distinctive movement, type idea, score and ending of each film. Compare all the boards at the same size without names. Replace any shared composition or move that would make two films interchangeable. Respect preferences learned across the series.

## Compose the change

**Start at the end.** Lay out the complete mark at the optical center of the delivery frame. Center the union of symbol and name, allowing for transparent padding. Work back from the final still. Find a useful earlier shape or relationship that can return in this mark. Arrive in stages if it helps. Leave a clean, stationary, readable signature with no drift, extra tagline or late sparkle. A second or two of stillness often works well. Let the sound resolve.

**Build an original sequence.** In a short board, show the first promise, what creates it, several connected changes, the strongest result and the ending. Vary density and rhythm. Give the best parts a specific beginning, consequence and later payoff. Make sure a viewer could identify what the product does. Test the most ambitious changes on a stationary camera with the pointer hidden. If all movement disappears, redesign the subject before adding a lens move.

**Give each transition a reason.** Write the last clear shape, its action, what comes out of it and what remains still. Make one of position, contour, color, motion or sound easy to follow across the join. Try a direct cut against the more elaborate version. Keep the simpler one when it lands better. Avoid detached keyboard icons, arbitrary folded shapes, disconnected abstract inserts, repeated flying panels and back-to-back pushes and pulls. Save perspective changes for new information.

**Make type part of the picture.** Let a word create space for a moving result, a changing value alter a sentence or a new meaning appear inside an existing opening. Shape and measure complete groups. Choreograph their widths, masks and baseline together. Start the new action before all secondary motion has settled. Protect the time it takes to read. A word can remain perfectly still while the surrounding composition changes. See [Type and visual effects](references/type-and-vfx.md) for precise lettering, masks and geometry.

## Score before locking picture

Audition several professionally produced tracks from allowed sources. Verify terms for the actual recording, edits, synchronization and intended distribution. Record the artist, license, URL, required attribution and edit decisions. Choose different music across a series. Keep a list of tracks already in use. The [sound guide](references/tools.md) shows how to exclude source pages linked in earlier credits and rank candidates by musical character. Compare at the same perceived loudness against the difficult passage. Listen for contrast, a useful rest, an accent for the change and a real ending.

Make a single event list for the edit, impulses, visible contacts and foley. Time from absolute seconds or beats. Bring a preparatory sound forward, let a movement peak lead a landing, give the main contact its own frequency space and leave some actions silent. Change the texture when the material changes. Use real recorded layers where useful. Align the actual attack after trim, rate and processing. Verify both the isolated take and its relationship to the music. Avoid a click or sweep on every cut. A short gap can make a tiny action land.

## Build and test

Keep an editable project with commands and source records. Choose an appropriate renderer for the scene. The optional [tools](references/tools.md) run independently of any repository. Python, Skia, a native editor, WebGL or true 3D can all produce a strong result. Model real volume when the lens exposes a new surface. Keep light, masks, blur, focus and shadows attached to the right layer.

1. **Solve the hard seconds early.** Plan to the frame. Test the opening, the most demanding join, the strongest result and the mark. [Compare two genuinely different treatments](references/tools.md#compare-two-moments) on identical audio. Align them on the action you want the viewer to notice. Use stills and position plots during design when the user has asked to delay rendering. After design, make a short scored proof over an actual boundary. On a Rec.709 H.264 delivery, [check its color tags](references/tools.md#check-color-on-a-short-proof) before the long render. Review at full size and phone width. Fix the weaker choice.
2. **Control time.** Work in seconds and latch discrete edits at integer frames. Give each element its own onset, fastest point and arrival. Let fast movement carry through a cut, slow the last small distance and hold when the viewer must read. Inspect exposed edges and texture at speed. Confine shutter samples to their shot. Use directional exposure on moving parts. Render at the requested cadence. Avoid repeated lower-rate images presented as new animation.
3. **Protect the workstation.** Check free memory, storage, processor and GPU headroom. Serialize heavy work on shared machines. Use small proofs, bounded worker counts, cached layers, recoverable segments and piped encodes. Profile the difficult shot before compromising detail. Keep the last good export until the replacement passes review.
4. **Listen to the master.** For web, start near −15 to −14 LUFS integrated and below −1 dBTP after encoding. Check stereo, quiet playback, mono, the lead-in, the strongest transitions and the final decay. Inspect the decoded signal for late attacks and explain what remains uncertain if direct listening or matching is unavailable.

## Finish from the exported file

Use [the review workflow](references/tools.md#review-a-delivered-file) for cadence, audio, timed edit samples, contact sheets and local playback. Check the requested duration, decoded frame count, timestamps, color, dimensions, playback, seeking and audio presence. Inspect any flagged join or flash. A clean technical check is only the start.

Watch the cut once at phone width on mute. State what changed and why. Watch again with sound. Compare the weakest passage to a strong reference or the best internal proposal at matched speed. If a sequence relies on a camera oscillation, menu clicking or another title, replace its weakest movement with a product-specific visual event. Check consecutive frames through masks, contacts and type, then normal speed again. Inspect the entire closing hold and the last audible moment. Rebuild and recheck fixes.

Deliver the playable movie first. Include the editable source or rebuild path, concise credits and material limits. Identify fictional content, staged UI and real captures accurately. Publish only what the user authorized. Keep third-party source files separate from redistributable packages.

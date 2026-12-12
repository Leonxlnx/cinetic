---
name: cinetic-studio
description: Direct, animate, score and verify a finished product video from a prompt or an existing project. Use for launch films, feature ads, UI demos, motion design, kinetic typography, tactile 3D reveals, polished transitions, musical edits, sound effects and review of rendered motion. Works with or without a reference clip.
license: MIT
---

# Cinetic Studio

When asked for a video, make a playable movie. Use the actual product, a single consequential action and a result worth watching twice. Take creative ownership of a loose brief. A reference clip is optional. This folder contains the full method.

**Use sans serif throughout.** This includes the smallest UI label, italic, number, line of code, caption and end card. Exclude serifs, slabs, script, handwriting and decorative fallbacks. Inspect the actual glyphs. Choose a faithful product view and an approved symbol when a wordmark would conflict. Preserve brand assets intact. Apply a different typographic direction only on an explicit request.

## 1. Find the film

Read the request for the product, audience, destination, duration, sound, mandatory details and anything to preserve. Keep the requested constraints. If open, start at 1920 × 1080, 60 fps, 35–45 seconds for a launch, shorter for a teaser. For portrait, design the shot down the long axis and leave room for platform controls. Plan the master at its real aspect ratio.

**Get the evidence.** Look in the supplied project, approved product materials and current first-party documentation. Find the actual mark, icon, type, real UI before and after the interaction, and a product-specific input you can animate. Check feature availability, titles, settings, order of operations and claims. Prefer a sanitized capture or a precisely measured reconstruction of the relevant region. Keep personal data and private accounts out of the picture. Keep source URLs, licenses, edits and reconstruction notes with the project.

**Choose three different ways in.** For each, describe the opening frame, the decisive action, and the transformed last frame. Choose the most specific, visually surprising route that the available assets can support. Reject a treatment that survives swapping in a competitor’s logo. The result should make sense on mute. Put the best idea into the largest and most legible shot. Read [Directing from the product](references/directing.md) for practical choices, especially without a style reference.

**Commit to a world.** Choose a type voice, surface, active color, light direction and motion behavior. Derive them from the product and what it acts on. Give color changes meaning. Use distinct depths with visible jobs, like a hard contact edge against soft reflected light. Cut decorative badges, arbitrary HUDs, glowing loops, generic gradient blobs, filler captions and repetitive title cards. A beautifully set phrase can be the subject of a shot. Avoid making a presentation with entrance effects.

**Try a purely graphic treatment first.** Find one element from the interaction that can lead the whole film. Let it change function several times while its identity stays clear. A time column on a gig poster can dance with each act, sort the schedule, then become the grid of the exported sheet. Draw a four-frame sequence with that element highlighted. Remove any detour that breaks the chain. Reach for location footage or physical scenery only when the story needs it.

For several films, change the story form, visual medium, kind of movement, sound family and ending. Keep a shared list of reserved tracks and opening ideas. Study supplied references for scale, phrasing, timing and contrast. Design original artwork and shots.

**Direct the lettering and effects before the edit.** Read [Let type change the picture](references/type-and-vfx.md) for a launch, a VFX brief or any cut with generic-looking motion. Write the line the viewer should remember. Decide what the letters are made of, what crosses in front of them and how one word can cause the next shot. Sketch three views of that event at very different scales. For an expressive launch, give the opening, the product interaction and the result their own visual ideas. Make one of them a surprise even after the viewer understands the product.

## 2. Establish the picture and sound together

Choose a professional recording early. Locate a phrase that can carry the action, the first clear attack, a natural reduction in density and a convincing ending. Draft a compact shot list in the film project. Include the frame or beat, what the eye follows, the action, what changes, the object carried forward and the sound. Use one event list for visual state, physical reactions, foley and timing receipts. Compute frame numbers from absolute time.

For an open 40-second brief, one possible cut follows. Change the proportions with the idea. A film can begin with the finished object, a problem in progress, an extreme detail or a surprising sound.

| Time | Picture | Cut or movement |
| --- | --- | --- |
| 0–3 s | Reveal a striking part of the outcome or the cost of the old way. | Begin in motion. Save a detail for the return. |
| 3–9 s | Make the goal and its tool recognizable. | Follow an actual object or selection into the product. |
| 9–16 s | Show the change a person makes. | Approach, make contact, let the control answer, then reveal what changed. |
| 16–26 s | Prove cause and effect. | Change scale, depth or location as a consequence of the action. |
| 26–35 s | Experience the outcome at full size. | Save the boldest camera, physical effect or typography for the evidence. |
| 35–40 s | Resolve the opening and identify the product. | Let the last action form or cut to a clear, stable signature. Keep the musical tail. |

Vary the timing. A meaningful change every 0.8–2.2 seconds can be a new verb, a continuing reveal or a response inside a longer shot. Leave fewer simultaneous things to read. Let one surprising moment breathe. Compress waits, preserve causality and identify time compression in the handoff.

**Solve the hard shots first.** Render the opening, the hardest interaction at contact, the payoff and the most ambitious handoff. Test a scored 5–9 second sequence that crosses from one to the next before committing a long timeline. Compare two genuinely different ways to make the change, at the same volume. Inspect each at delivery size and at 360 px wide. What can someone name in one glance? Which edge breaks, label disappears, reflection crawls or object passes through another? If the spread resembles the same floating panel four times, redesign it now.

## 3. Make motion carry information

- **Type.** Shape text with the correct font loaded, kerning enabled and measured advances. Work optically around punctuation and curves. Start around 100–170 px for a short phrase at 1080p and 36–54 px for a crucial control. Move closer when needed. Allow roughly 0.35 seconds per word plus 0.35 seconds after the reveal, then test the read. Keep clear of the picture edge. Animate a phrase with its subject or use its baseline, weight or mask to express the action. Avoid repeated letter rises, tracking sweeps and fading placeholder copy.
- **Interaction.** Stage intent, approach, contact, response and verification. Try 300–600 ms on a shallow arc, 45–80 ms to compress and 130–230 ms to release. Target a real hit region away from key letters. Keep the pointer tip attached during zoom, drag and release. A touch should change the local control. Show a short typed tail at human speed. Inspect idle, press, first response and settled UI at phone size.
- **Continuous moves.** Describe each handoff with a verb. Pin the focal point to a screen path, interpolate scale by ratio and derive translation from that pinned point at every sample. When objects trade places, match silhouette, apparent size, center, travel direction, angular speed and light. Reparent once. A foreground object can conceal a handover. Use a hard cut when it makes the idea clearer. Match momentum or land the change on a musical accent.
- **Weight.** For a move between rests try `p=x²/(x²+(1-x)²)` with normalized time x. For an arrival already in motion try `1-(1-x)^4`. Let the last ten percent take real time. For a fly-through, carry nonzero velocity across the shared pose. Allow elastic overshoot only where the material permits it. Keep writing stable during the read. Use contact, reflection and visible settling to convey weight.
- **Effects.** Give the viewer something surprising to follow across cuts. Carry the actual mask, data, reflection, shape or altered light from the demonstration into its consequence. Change scale and material. If a camera reveals another face, use real geometry, occlusion and light. Seat a moving part in its housing and check its extremes. Keep detail attached to the material. Give even a quiet control a small, specific response. Leave time to absorb the result, then move on.
- **Exposure.** Evaluate motion deterministically from the time. For a fast move at 60 fps, test 4–8 subframes over 35–50 percent of a frame. Latch discrete values, text, step changes and counters at the integer frame. Keep the shutter inside a cut. Reduce samples on still shots. Avoid fake 60 fps from doubled pictures. Inspect moving texture, mask edges and silhouette at actual playback size.

## 4. Score, render and inspect

This skill is independent of any repo. Work in a separate film directory. Choose the strongest available renderer for the shots. Use a native project when supplied. Python with Skia and OpenGL, a browser renderer, a compositing timeline and true 3D scenes are all viable. Make keyframes reproducible. Save the build command, material sources and cue sheet next to the source.

**Budget.** Check free memory, disk and GPU sharing. Test a representative difficult second and measure throughput. Keep heavy jobs serial on a shared machine. Use small proofs, bounded worker counts, cached static layers, resumable segments and piped encodes. Profile wall and CPU time per draw call before reducing visible quality. Preserve the previous good render until the replacement passes review.

**Sound.** Choose a few families of real recordings related to touch, motion and place. Align the recorded attack to contact, a sweep’s peak to peak velocity and weight to the landing. Retain the useful lead-in. Check the isolated sound after speed, trim and filtering. A perfectly placed file can still contain a late click. Listen for both the first movement and the main snap. Then verify the mix separately. Give the main event room by thinning the arrangement or lowering the bed ahead of it. Vary similar takes or pitch subtly. Leave secondary movement quiet. Cut the score on musical boundaries and preserve the composer’s resolution when possible. For web, start near −15 to −14 LUFS integrated and below −1 dBTP after encoding. Listen at normal and low volume, also checking mono and the ending. If direct listening is unavailable, inspect onsets, levels and a time-aligned waveform and disclose that limit.

**Optional tools.** See [Working commands](references/tools.md) for an end-to-end example. Run Python 3 scripts relative to this folder with FFmpeg and ffprobe on PATH. Recording analysis, rendering and mixing need NumPy. Vector lettering uses Skia and HarfBuzz.

- [sound.py](scripts/sound.py) finds scores and effects by mood, instrument or action in the [source list](references/catalog.json). Try `suggest music --match "pulse synth"` and `suggest fx --match paper`. Check the recording’s terms, index the cleared local take and prepare its public credit. Vary composers, instrumentation and timing across a collection.
- [rhythm.py](scripts/rhythm.py) measures pulse, attack candidates, bass changes and phrase breaks in the actual recording. Confirm the downbeat. Trust the excerpt over a catalog estimate.
- [stage.py](scripts/stage.py) supplies camera registration, contour and velocity checks at cuts, subframe exposure, resumable rendering, musical edits, recorded cues, ducking and two-pass mastering. Use `sync_cues` to check known recordings against the encoded result.
- [lettering.py](scripts/lettering.py) checks fonts, draws a comparison sheet, animates variable axes, shapes and measures glyphs, traces outlines, finds clear openings and builds beveled solids. Try `python <scripts>/lettering.py --specimen type.png fonts/Display.ttf`. Check the sample by eye. For another renderer, inspect the final resolved face of every run.
- [review.py](scripts/review.py) decodes the finished file, measures cadence and audio, builds proof strips and can generate a local frame review player. For a web master try `python <scripts>/review.py launch.mp4 --fps 60 --size 1920x1080 --seconds 40 --max-peak -1 --web --strict-cadence --auto --html --detail 360 960 540 --out proof`. Adapt the targets and choose a real contact frame and pixel for the 1:1 detail. For a minimum use `--minimum 40` in place of exact seconds. Inspect the PNGs.

## 5. Finish in passes

1. **Picture.** Read the overview muted at phone width. Name the task, decisive control and outcome. Check the first and final frames. Scan every title, number, code sample, UI state and subtitle for stray serif or fallback glyphs. Cut the weakest redundant beat. Compare a substantially different treatment for the least convincing shot.
2. **Motion.** Inspect the complete moving cut. For each consequential transition, examine consecutive frames before, through and after contact at quarter speed and then at full speed. Follow one corner, a pointer tip, a printed seam or the active cell. Fix occlusion, edge crops, accidental holds, pops, aliasing and direction reversals. Check any flagged flash at its recorded position. A deliberate cut or a changing number can legitimately register.
3. **Mix.** Verify important contacts against isolated cues and the mix. Check the sound change matches the pictured state. Watch the whole film again with the soundtrack. Revise the timing if the best picture happens between the beats.
4. **Master.** Re-render fixes. Check the actual final mux for dimensions, decoded frame count, duration, playback cadence, audio presence, sync, loudness, peak, legible ending and playback. Compare the repaired shots to the approved material. Passing automated checks cannot judge art direction.

Deliver the playable movie first. Include concise credits, the editable project and a practical rebuild path. Distinguish measured reconstructions, fictional sample data and cinematic effects from real captures. Keep raw stock and restricted brand assets out of redistributable packages. Identify any material rights or verification limits. Never promise that a numerical score guarantees taste.

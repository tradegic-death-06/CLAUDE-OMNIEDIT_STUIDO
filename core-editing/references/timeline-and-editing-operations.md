# Timeline and Editing Operations

## 1. Timeline model

An NLE timeline represents an edited composition over time. It commonly contains a time ruler and playhead, video and audio tracks, clip instances, source in/out ranges, gaps, transitions, effects, keyframes, and sequence-level settings.

A timeline clip is an editorial instance of source media. Several timeline instances may refer to one source file while using different ranges or effects.

## 2. Source time and sequence time

Keep these concepts separate:
- **Source time:** position within the original media.
- **Sequence time:** position within the edited timeline.
- **Timecode:** a position label interpreted according to a timebase and numbering convention.
- **Duration:** elapsed time or frame count interpreted using the relevant rate.

A source clip may begin at a non-zero timecode. A sequence may use a different frame rate from the source. Do not calculate edit points from displayed time alone without checking the NLE's conform and timecode behavior.

## 3. Insert and overwrite

### Insert edit

An insert places selected source material at a target position and shifts downstream material on affected tracks to make room, subject to track targeting and application behavior.

Use it when adding material without replacing downstream content. Check track targeting, sync locks, linked selection, and whether all intended tracks will move.

### Overwrite edit

An overwrite places selected material at the destination and replaces timeline material occupying the affected range on targeted tracks.

Use it when replacing existing material while retaining surrounding timeline positions. Check that the source duration and destination range are correct and that no unintended content is replaced.

## 4. Append and three-/four-point editing

An append operation places material after existing sequence content or at an application-defined append position. Confirm the application's behavior.

Three-point editing uses three timing points to determine an edit; the remaining boundary is inferred by the NLE. Four-point editing specifies both source and destination boundaries. If durations differ, the application resolves the mismatch according to its fit, trim, or overwrite behavior.

Confirm whether marks are inclusive or exclusive and how the application handles duration mismatch.

## 5. Core trim operations

### Ripple trim
Changes a clip boundary and closes or opens timeline duration by moving downstream material on affected tracks. Verify sync locks, track scope, and the position of music, captions, graphics, and other timed elements.

### Roll trim
Moves an edit point between adjacent clips while preserving the combined duration of the region. One clip becomes longer as the other becomes shorter. Confirm that both clips have adequate source handles and that action or dialogue remains continuous.

### Slip edit
Changes the source in/out range used by a timeline clip while preserving its timeline position and duration. Use it when the clip's placement is correct but a better source moment exists within the same media.

### Slide edit
Moves a clip earlier or later while adjusting neighboring edit points to preserve the overall duration of the affected region, where supported. Confirm handles and re-evaluate neighboring shots.

## 6. Lift, extract, delete, and ripple delete

These terms are application-dependent:
- **Lift:** commonly removes selected material while leaving a gap.
- **Extract:** commonly removes selected material and closes the gap on affected tracks.
- **Delete:** may remove an item without ripple, depending on context.
- **Ripple delete:** removes an item or gap and shifts downstream material to close the duration.

Never assume behavior from a label alone. Confirm target tracks and resulting timeline.

## 7. Tracks and synchronization

Tracks provide layered organisation for compositing and mixing. Common practices include:
- Organise dialogue, production sound, music, effects, graphics, and captions logically.
- Use descriptive track names.
- Lock tracks that must not change during an operation.
- Confirm track targeting before insert, overwrite, or ripple operations.
- Use sync locks intentionally.
- Understand linked selection and grouped media.
- Check sync after moving or trimming linked elements.

Video compositing order and audio mixing order may differ by application. Verify the NLE's track hierarchy and routing model.

## 8. Gaps, overlaps, and transitions

A gap is an interval with no clip on a given track. It may be intentional, such as a pause or a space for a later element. An unintended gap can create black frames or silence.

An overlap occurs when clips occupy intersecting timeline time on separate tracks or through a transition. Overlaps may be intentional for compositing or audio layering.

A transition uses source handles according to the NLE's implementation. It may fail or shorten unexpectedly when adequate handles are unavailable.

## 9. Frame-level verification

After a precision edit:
- Inspect the frame immediately before the cut.
- Inspect the first frame after the cut.
- Play through the edit at normal speed.
- Check for flash frames, black frames, repeated frames, or unintended freezes.
- Check audio continuity and sync.
- Check downstream timing and markers.
- Confirm captions and graphics remain aligned.

Do not rely solely on a zoomed-out timeline view.

## 10. Safe operation protocol

Before a high-impact operation:
1. Save the project.
2. Duplicate the sequence or create a version checkpoint when appropriate.
3. Confirm the active sequence.
4. Confirm source and destination.
5. Confirm track targeting and locks.
6. Predict whether the operation changes duration or downstream positions.
7. Perform only the authorised operation.
8. Verify the affected region and downstream sync.
9. Save a new milestone if the change is approved.

## 11. Application differences

NLEs use different names, shortcuts, and defaults for similar operations. Do not assume a command, menu path, trim mode, track behavior, or export setting is universal. Establish the application and version before giving version-sensitive instructions. Prefer current official documentation for exact behavior.
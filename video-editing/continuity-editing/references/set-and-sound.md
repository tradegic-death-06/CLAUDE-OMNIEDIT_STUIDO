# Set, light and sound

## Props and wardrobe

Annotate only items the viewer can see and remember: a glass, a letter, a jacket. A changed item counts 0.5 (two changes reach 1.0); list an item as `critical_props` when the story depends on its state and one change counts as 1.0. Only items present in both shots are compared; absence is not a mismatch.

## Lighting

The eye catches the largest cue, so the component is the worst of colour temperature (200 K tolerance, full at 1500 K), exposure (0.3 EV to 1.5 EV) and key direction (15 to 75 degrees). Colour temperature and exposure can be graded; a moved key light cannot, so the fix recommends another take.

## Sound

Room tone should not step more than 2 dB across a cut; at 10 dB it is audible as a new room. An ambience bed that changes id scores 1.0 and a music bed that changes scores 0.6. A `sound_bridge` cover keeps 30 percent of the score. The fix overlaps the beds with a 120 ms crossfade, or 400 ms when the step exceeds 5 dB or the ambience changes.

## Time of day

Within one scene, time of day moves only forward and slowly. The component is the distance on the seven-step day cycle: one step 0.5, two or more 1.0. A declared `time_transition` cover reduces it to 10 percent.

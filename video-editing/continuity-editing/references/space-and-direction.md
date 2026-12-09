# Space and direction

## The 180 degree line

Two characters facing each other define a line between them. Keep every camera on one side of it (`axis_side` A or B) and each character stays on the same side of the frame. Cross it and left and right swap, which the viewer reads as the characters changing places.

Ways to cross legitimately, which the skill reads as covers:

- `neutral_shot`: a head-on or tail-on shot that sits on the line itself and resets the viewer's map (the default fix, 1.5 s).
- `camera_move`: a visible move across the line inside one shot.
- `cutaway`: a shot elsewhere that lets the viewer forget the old side. It only relieves 70 percent of the axis score, because a quick return can still jar.

## Screen direction

A subject leaving frame right should enter the next shot from the left. `screen_direction` compares the outgoing tail with the incoming head: left to right is a reversal (1.0), toward to away is a depth reversal (0.5), and a static subject cannot reverse.

## Angle and size

Two shots of one subject at the same size and fewer than 30 degrees apart look like a jump. The rule asks for either a larger angle change or a size step. One size step halves the shortfall; two steps remove it.

## Position

When a subject sits at 0.3 of the frame width in one shot and 0.7 in the next at similar size, it appears to teleport. The tolerance is 8 percent of the width, full risk at 35 percent.

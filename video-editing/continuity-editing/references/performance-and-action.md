# Performance and action

## Eyelines in shot and reverse shot

Two characters facing each other look in opposite screen directions: one looks right, the other looks left. If both look the same way the conversation seems to be with somebody off screen. Height matters too; a pair of eyelines 10 degrees apart makes one character look at the other's chin. Tolerance is 5 degrees, full risk at 25 degrees, and the height component is capped at 0.8 because it is usually fixable by a small reframe.

## Action phases

Describe a continuous action (pouring tea, crossing a road, opening a door) as a phase from 0 to 1. At a cut on action, the incoming shot should begin where the outgoing one ended:

- A skipped slice up to 5 percent is invisible; at 30 percent it reads as a jump.
- A repeated slice up to 5 percent can pass as overlap; at 20 percent the action visibly plays twice.

Supply `duration_s` and the report converts the phase gap into seconds to move the in-point.

## Cutaways

A cutaway hides action and position mismatches, but not eyeline or axis problems caused by the cutaway shot itself. The cover factors are listed in `SKILL.md` and in `scoring.COVER_EFFECT`.

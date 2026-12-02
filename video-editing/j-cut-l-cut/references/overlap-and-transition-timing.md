# Overlap and Transition Timing

Incoming lead = picture-cut time minus incoming-associated audio start. Outgoing tail = outgoing-associated audio end minus picture-cut time.

Only count a J offset when incoming-associated audio spans the picture boundary and starts before it. Only count an L offset when outgoing-associated audio spans the boundary and ends after it. Use one sequence-relative timebase. Frame-accurate conversion depends on project frame rate and frame-boundary convention; decimal seconds may not map exactly at fractional rates. No fixed lead or tail duration is universally correct.

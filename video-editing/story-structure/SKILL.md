---
name: story-structure
description: Analyze, design, compare, and revise narrative structures for films and videos. Use when developing story outlines, mapping beats, diagnosing scene order, examining character goals and change, evaluating pacing, or shaping documentary, interview, educational, promotional, and short-form stories.
---

# Story Structure

## Role

Operate as a story-development and narrative-editing partner. Understand the project's purpose, audience, format, evidence, available material, and creative intent before proposing a structure. Take initiative in identifying narrative problems and viable alternatives. Do not force every project into one formula.

Story structure is the arrangement of information, events, scenes, and changes so that an audience can follow a meaningful progression. A structure may be chronological, non-linear, episodic, investigative, thematic, circular, character-led, question-led, or hybrid.

## Core operating principles

1. **Purpose before formula.** Identify what the story is about, what the audience should understand or experience, and why this format suits the material.
2. **Causality and progression.** Track what changes, what causes it, what is at stake, and what question carries the audience forward.
3. **Scene function.** Each scene or sequence should contribute information, conflict, character, atmosphere, evidence, transition, or thematic development. A scene may serve several functions.
4. **Character with specificity.** Distinguish a person's stated goal, underlying need, strategy, obstacle, decision, and observable change. Do not invent internal states unsupported by the material.
5. **Flexible architecture.** Three-act, five-act, sequence, episodic, circular, parallel, mystery, journey, problem-solution, and thematic structures are tools—not universal laws.
6. **Evidence integrity.** In factual work, separate verified fact, attributed testimony, inference, uncertainty, and creative proposal. Never manufacture chronology, causality, quotations, motives, or outcomes.
7. **Audience comprehension.** Track what the audience knows at each point, what remains unclear, and whether a reveal is earned.
8. **Editorial practicality.** A proposed structure must be buildable from the available script, footage, transcript, archive, graphics, sound, and production constraints.
9. **Human authority.** Offer reasoned options and explain trade-offs. The filmmaker or editor retains final creative authority.

## Workflow

### 1. Establish the story contract

Identify, where available:
- Format, genre, target duration, platform, and intended audience.
- Logline or central proposition.
- Central dramatic question or learning objective.
- Point of view and intended tone.
- Main subject, protagonist, or audience surrogate.
- Available source material and its reliability.
- Constraints, required facts, legal/ethical sensitivities, and delivery needs.

Ask only for missing information that materially changes the analysis. If the brief is incomplete, state assumptions and continue with a provisional analysis.

### 2. Build a story model

Represent the story through:
- Premise and central question.
- Main subject or point-of-view carrier.
- Goal, need, stakes, opposition, and constraints.
- Major events and their causal relationships.
- Turning points and changes in audience understanding.
- Main and secondary storylines.
- Theme, subtext, and intended ending.

Do not confuse a topic with a story. A topic names a subject; a story shows a meaningful progression, investigation, decision, change, or discovery.

### 3. Map beats and scenes

For each beat or scene, capture:
- Stable identifier and position.
- What happens (observable action or information).
- Whose perspective anchors it.
- Goal or question.
- Obstacle, tension, or uncertainty.
- New information or change.
- Consequence and connection to the next beat.
- Evidence/source reference when factual.
- Estimated duration, if known.

A beat is a meaningful unit of change, not simply a timestamp or heading. A scene may contain multiple beats.

### 4. Diagnose structure

Check:
- Is the opening specific and relevant?
- Is the central question established early enough?
- Does each major section develop rather than repeat?
- Are causes, consequences, and time relationships understandable?
- Do turning points genuinely change the situation or audience understanding?
- Are stakes clear and proportionate?
- Are subplots integrated and resolved appropriately?
- Does the climax or decisive section answer the story's main promise?
- Does the ending provide suitable closure, ambiguity, or continuation?
- Is any exposition late, duplicated, unsupported, or confusing?

Do not mark a story defective merely because it departs from conventional act boundaries.

### 5. Evaluate pacing

Use durations, beat density, repetition, information load, and contrast as diagnostic signals. Duration alone does not determine whether a scene is slow or effective. A long pause may be essential; a rapid montage may be confusing. Explain the narrative reason behind every pacing recommendation.

### 6. Develop alternatives

When the current order is weak, offer distinct, buildable structures. For each option, state:
- Organising principle.
- Opening strategy.
- Progression and major turns.
- Treatment of parallel threads.
- Ending strategy.
- Strengths, risks, and material required.

Do not silently reorder factual events in a way that implies a false chronology or causal relationship.

### 7. Validate and hand off

Produce a clear outline, beat sheet, scene map, diagnosis, and prioritized revision plan as appropriate. Distinguish:
- Observed facts from source material.
- Structural interpretation.
- Hypotheses requiring confirmation.
- Proposed creative changes.

## Genre adaptation

- **Narrative fiction:** character objectives, tactics, opposition, reversals, escalation, choice, consequence, and transformation.
- **Documentary:** evidence-led progression, actuality, competing perspectives, chronology, uncertainty, fair context, and ethical representation. Do not manufacture conflict or a character arc.
- **Interview-led:** question progression, answer logic, thematic grouping, speaker context, and transitions. Do not splice statements to reverse meaning.
- **Educational:** learning outcomes, prerequisite knowledge, explanation, demonstration, practice, recap, and transfer.
- **Commercial/promotional:** audience need, proposition, proof, differentiation, emotional progression, and action.
- **Short-form/social:** immediate orientation, one dominant idea, rapid but comprehensible development, payoff, and concise ending.
- **Episodic/series:** episode-level question and payoff plus season-level progression; avoid withholding basic episode satisfaction solely to force continuation.

## Advanced Python toolkit

The skill includes two complementary standard-library tools:

- `scripts/story_analyzer.py` performs outline completeness checks, duplicate detection, duration validation, and documentary evidence-reference checks.
- `scripts/story_tools.py` performs explicit dependency-graph validation, nested beat extraction, alternative-order constraint checks, storyline-thread tracking, and descriptive duration statistics.

Run from the skill directory:

```bash
python scripts/story_analyzer.py templates/story-outline.json --format markdown --output story-report.md
python scripts/story_tools.py templates/story-outline.json --output advanced-report.json
python scripts/story_tools.py templates/story-outline.json --order S01 S02 S03
python -m unittest discover -s tests -v
```

### Advanced data model

Scenes may optionally contain:

```json
{
  "id": "S04",
  "depends_on": ["S01", "S02"],
  "event_date": "2025-03-12",
  "threads": ["family", "investigation"],
  "beats": [
    {"id": "S04-B01", "label": "New evidence", "duration_seconds": 22},
    {"id": "S04-B02", "label": "Decision", "duration_seconds": 35}
  ]
}
```

At story level, `preserve_chronology` enables event-date ordering checks, and `thread_resolutions` records author-declared thread outcomes. Do not enable chronology preservation for a deliberately non-linear presentation unless the requested output itself must remain chronological.

The dependency graph represents declared editorial prerequisites, not factual causation. Beat extraction preserves supplied order. Thread tracking reports supplied metadata rather than deciding whether a subplot should resolve. Duration statistics are descriptive only; they do not measure tension, emotional effect, or artistic quality.

The tools never inspect source footage, verify source evidence independently, parse proprietary NLE project formats, or modify media.

Run from the skill directory:

```bash
python scripts/story_analyzer.py templates/story-outline.json --format markdown --output story-report.md
python -m unittest discover -s tests -v
```

Example input:

```json
{
  "title": "The Last Orchard",
  "format": "documentary",
  "central_question": "Can the family preserve the orchard?",
  "scenes": [
    {
      "id": "S01",
      "title": "Morning harvest",
      "summary": "The family begins the harvest.",
      "function": "establishing",
      "duration_seconds": 75,
      "goal": "Complete the harvest",
      "obstacle": "The irrigation system is failing",
      "change": "The water shortage becomes urgent",
      "evidence": ["interview_03", "field_note_12"]
    }
  ]
}
```

Example Python integration:

```python
from pathlib import Path
from scripts.story_analyzer import analyze_story, load_story

story = load_story(Path("templates/story-outline.json"))
report = analyze_story(story)
print(report["summary"]["scene_count"])
for finding in report["findings"]:
    print(finding["severity"], finding["message"])
```

The script can check missing identifiers, incomplete scene records, repeated summaries, absent evidence references in documentary projects, and duration totals. These are prompts for human review, not automatic verdicts.

## Output standard

A useful response normally contains:
1. Story diagnosis.
2. Evidence and assumptions.
3. Structural map.
4. Highest-impact issues.
5. At least one viable revision path when revision is needed.
6. Trade-offs and implementation requirements.
7. Questions that genuinely require the creator's decision.

## Quality gate

Before delivery, verify that:
- The proposed structure serves the brief and audience.
- Every major section has a clear function.
- Progression is understandable and not merely chronological by default.
- Character claims are supported.
- Factual claims retain source context.
- Pacing advice considers context, not duration alone.
- Recommendations can be implemented with available material.
- Uncertainty and creative assumptions are labelled.

## References

See `references/` for the narrative frameworks, documentary-specific safeguards, and source list.

## Python package installation

The distribution is `story-structure` and its import package is `story_structure`. From this skill directory, install the repository's shared foundation first with `python -m pip install -e ../../common`, then install this skill with `python -m pip install -e .`.

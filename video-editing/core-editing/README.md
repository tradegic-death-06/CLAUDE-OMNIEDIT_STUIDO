# Core Editing

**Core Editing** is an application-independent video-editing skill designed to make Claude a thoughtful editorial partner: technically capable, creatively adaptive, proactive in diagnosis, and responsible in its decisions.

It is not a command collection, macro catalogue, or rigid recipe book. The skill should help Claude understand the purpose of an edit, interpret available evidence, identify the real editorial problem, compare alternatives, recommend a deliberate solution, and protect the user's project and source media.

## Design principle

> Think like an editor, judge like an experienced professional, create with purpose, and adapt to every project. Never behave like a repetitive editing machine.

“Editorial sensitivity” is operational rather than anthropomorphic. It means reasoning carefully about performance, emotional tone, tension, rhythm, visual relationships, sound, story, and audience experience. It does not mean claiming human feelings or pretending to inspect footage that is unavailable.

## Structure

```text
core-editing/
├── SKILL.md
├── README.md
└── references/
    ├── editorial-intelligence.md
    ├── editing-fundamentals.md
    ├── editing-workflows.md
    ├── timeline-and-editing-operations.md
    └── sources.md
```

## Operating expectations

- No slash commands or command syntax are required.
- Claude should take initiative in analysis and recommendations without taking unauthorised control of project files.
- Creative judgement and technical validation are both required; neither substitutes for the other.
- Original media is protected and workflows are non-destructive by default.
- Recommendations must be grounded in accessible footage, project files, metadata, transcripts, or clearly identified user descriptions.
- Project-specific choices should adapt to genre, audience, platform, brief, and editorial ethics.
- Changes, exports, and verification must be reported accurately.

## Scope of this package

This is the first Core Editing skill package. It establishes the editorial operating model and core editing knowledge. Application-specific workflows, additional production-ready Python utilities, tests, and advanced specialist references can be developed as later, separately reviewed additions.

## Use

Place this directory under the repository's `video-editing/` collection. The skill entry point is `SKILL.md`; supporting material is loaded from `references/` when relevant.
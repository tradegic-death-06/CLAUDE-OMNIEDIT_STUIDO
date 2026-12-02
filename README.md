# OMNIEDIT STUDIO — Claude Skill Library

A growing, practical skill library for **Claude**, focused on Animation and Video Editing. Each skill is designed to combine clear instructions, reusable workflows, technical references, and—where useful—working Python scripts and JSON configuration.

## Repository links

- **GitHub repository:** https://github.com/tradegic-death-06/CLAUDE-OMNIEDIT_STUIDO
- **HTTPS clone URL:** https://github.com/tradegic-death-06/CLAUDE-OMNIEDIT_STUIDO.git

### Clone the repository

Run this in a terminal:

```bash
git clone https://github.com/tradegic-death-06/CLAUDE-OMNIEDIT_STUIDO.git
cd CLAUDE-OMNIEDIT_STUIDO
```

This downloads the complete repository to your computer. Cloning alone does not automatically install every skill into Claude; use the relevant installation method below.

## Use the skills in Claude

### Claude.ai — upload a skill

Claude.ai custom Skills are uploaded as ZIP files. To prepare Core Editing from the cloned repository:

**macOS / Linux**

```bash
cd CLAUDE-OMNIEDIT_STUIDO/video-editing
zip -r core-editing.zip core-editing
```

**Windows PowerShell**

```powershell
Compress-Archive -Path .\video-editing\core-editing -DestinationPath .\core-editing.zip -Force
```

Then:

1. Open Claude and go to **Customize → Skills**.
2. Choose **Create skill → Upload a skill**.
3. Upload `core-editing.zip`.
4. Enable the skill in your Skills list.

The ZIP must contain the complete skill folder, including `SKILL.md` and its supporting files. Availability of custom Skills depends on your Claude plan and enabled features.

### Claude Code — install the skill locally

Claude Code discovers personal skills from `~/.claude/skills/`. After cloning the repository, copy the skill folder there.

**macOS / Linux**

```bash
mkdir -p ~/.claude/skills
cp -R video-editing/core-editing ~/.claude/skills/core-editing
```

**Windows PowerShell**

```powershell
New-Item -ItemType Directory -Force "$HOME\.claude\skills" | Out-Null
Copy-Item -Recurse .\video-editing\core-editing "$HOME\.claude\skills\core-editing"
```

Restart or reload your Claude Code session if needed, then check that Core Editing is available.

### Update your local copy

To download the latest repository changes:

```bash
cd CLAUDE-OMNIEDIT_STUIDO
git pull
```

If you have copied a skill into Claude Code's personal skills folder, copy the updated skill folder there again. If you uploaded a ZIP to Claude.ai, create and upload a fresh ZIP when you want to replace the installed version.

## Repository structure

```text
CLAUDE-OMNIEDIT_STUIDO/
├── animation/
│   └── README.md
├── video-editing/
│   ├── README.md
│   └── core-editing/
│       ├── SKILL.md
│       ├── scripts/
│       ├── config/
│       ├── schemas/
│       ├── tests/
│       └── references/
├── CONTRIBUTING.md
└── README.md
```

## Skill collections

- **[Animation](./animation/README.md)** — the collection entry point for animation skills and reference material.
- **[Video Editing](./video-editing/README.md)** — the collection entry point for video-editing skills and reference material.
- **[Core Editing](./video-editing/core-editing/README.md)** — editorial intelligence, editing workflows, technical media utilities, configuration, and tests.

## Current project status

- **Repository foundation:** established.
- **First skill — Core Editing v1.1:** advanced foundation completed.
- **Next stage:** develop additional skills across Animation and Video Editing, then expand and validate capabilities through practical use.

“Advanced foundation completed” does not mean every editing application is directly controlled. Native Premiere Pro / DaVinci Resolve timeline automation and proprietary project-file integrations are separate future capabilities.

## Content and quality principles

- Keep Animation and Video Editing clearly organised.
- Build skills around practical use, not repetitive descriptions.
- Put executable programs in real source files such as `.py`; use `.json` for structured configuration and data.
- Keep `SKILL.md` as Claude's skill entry point, with concrete code examples and clear guidance for using bundled scripts.
- Include meaningful validation, error handling, tests, and references where appropriate.
- Do not claim a capability is implemented until its code and behaviour have been checked.

## Contributing

See [CONTRIBUTING.md](./CONTRIBUTING.md) for repository contribution guidelines.

## Important links

- [Open the repository on GitHub](https://github.com/tradegic-death-06/CLAUDE-OMNIEDIT_STUIDO)
- [Browse Animation](./animation/README.md)
- [Browse Video Editing](./video-editing/README.md)
- [Read Core Editing](./video-editing/core-editing/SKILL.md)
- [Read contribution guidelines](./CONTRIBUTING.md)

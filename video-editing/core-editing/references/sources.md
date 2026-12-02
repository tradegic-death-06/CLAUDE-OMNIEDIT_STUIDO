# Sources and Further Reading

## Agent Skills architecture
1. Anthropic, [Agent Skills overview](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/overview)
2. Anthropic, [Agent Skills best practices](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices)
3. Anthropic, [Equipping agents with Agent Skills](https://www.anthropic.com/research/equipping-agents-for-the-real-world-with-agent-skills)

Use these for skill entry-point instructions, progressive disclosure, executable scripts, and the distinction between instructions and deterministic code.

## Media inspection
4. FFmpeg, [FFprobe documentation](https://ffmpeg.org/ffprobe.html)

Use FFprobe for container and stream inspection. Its JSON output is machine-readable, but metadata cannot establish creative quality or narrative meaning.

## Python implementation
5. Python, [subprocess documentation](https://docs.python.org/3/library/subprocess.html)
6. Python, [json documentation](https://docs.python.org/3/library/json.html)
7. Python, [unittest documentation](https://docs.python.org/3/library/unittest.html)
8. Python, [pathlib documentation](https://docs.python.org/3/library/pathlib.html)

Use argument-list subprocess calls, bounded timeouts, explicit JSON parsing, path-safe filesystem operations, and automated tests.

## Non-linear editing systems
9. Adobe, [Premiere Pro User Guide](https://helpx.adobe.com/premiere-pro/user-guide.html)
10. Blackmagic Design, [DaVinci Resolve Training and Documentation](https://www.blackmagicdesign.com/products/davinciresolve/training)
11. Avid, [Media Composer resources](https://www.avid.com/resource-center)

Use current vendor documentation for application-specific behavior. The bundled folder audit is not a native project parser for these applications.

## Source-use policy
- Prefer primary vendor and language documentation.
- Record relevant software versions for version-sensitive procedures.
- Do not present filesystem heuristics as application-level validation.
- Do not infer creative conclusions from technical metadata.
- Cite sources only for claims they directly support.

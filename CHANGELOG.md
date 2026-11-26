# Changelog

All notable changes to Picky are recorded here. Versions follow Semantic Versioning.

## [0.1.2] - 2026-11-27

### Added

- Three-way startup synchronization audit results, including earlier inconclusive and negative findings, reproducible evaluation assets, and the archived avoidance-first candidate.

### Fixed

- Restored the message explaining how to proceed when the Codex sh installer finds an existing destination.
- Corrected the v0.1.1 release heading and updated the README's experimental status.

## [0.1.1] - 2026-11-27

### Fixed

- The Claude Code PowerShell and sh installers accept LF and CRLF and verify the installed explicit-invocation setting.
- Manual installers copy only the runtime skill files and license.
- P1 defines whole-millisecond latency. P5 defines its fixture, ten questions, and reference answers.
- Activation and context-retention documentation now reflects what has been verified, including the Skills CLI limitation.

## [0.1.0] - 2026-11-27

### Added

- `SKILL.md`: conditional strategy substitution. Switch to a cheaper approach only when its result can be checked to be equally correct; keep the direct approach for small work, hard-to-verify substitutes, or when the full content is needed; retries after transient failures allowed; silent decision with no planning steps; defers to other instructions and skill rules.
- On-demand activation through platform metadata in `agents/`: `openai.yaml` with `allow_implicit_invocation: false` for Codex, and `claude-code.yaml` with `disable-model-invocation: true` for Claude Code, merged into the installed `SKILL.md` frontmatter. `SKILL.md` keeps only standard Agent Skills frontmatter.
- README with philosophy, compatibility, installation, usage, status, and limitations.
- `tests/cases.md`: manual evaluation cases, including negative cases where Picky should not change the approach.
- MIT license.

### Not included

- Measured token savings: none claimed.
- Hooks, scripts, telemetry, dependencies, or configuration changes.

# Picky

**Caveman saves words. Picky saves work.**

Picky is an agent skill for Claude Code and Codex. It asks the agent to notice when the approach it is about to take will cost more as the input grows, as steps repeat, or as attempts pile up, and to switch to a cheaper approach only when the cheaper result can be checked to be equally correct.

Version 0.1.0. Experimental. No token savings have been measured.

## Philosophy

Be selective about what you consume, execute, and produce.

Output compression tools make each step cheaper. Picky targets the number and size of the steps themselves. Typical substitutions:

- a program over the data instead of reading the data into context
- one batch operation instead of many similar edits or calls
- a query instead of a scan
- an artifact built once and reused instead of repeated lookups
- a new hypothesis instead of another attempt at a failing fix

Picky is conditional, not a rule list. It keeps the direct approach when the work is small, when the substitute would be harder to verify, or when correctness needs the full content. It allows retries after transient failures. It asks the agent to decide silently, without adding planning steps or narrating its strategy.

## What Picky is not

- Not an output compressor. Terse responses are Caveman's job.
- Not a tool router. It does not replace RTK, Context Mode, code-search instructions, or code-intelligence tools, and it makes no tool calls itself.
- Not a planner. It adds no mandatory planning step.
- Not an authority. Other instructions and skill rules take precedence over it.

## Compatibility

| | Claude Code | Codex |
|---|---|---|
| Format | Agent Skills `SKILL.md` | Agent Skills `SKILL.md` |
| On-demand activation | `disable-model-invocation: true` from `agents/claude-code.yaml`, merged into the installed `SKILL.md` | `policy.allow_implicit_invocation: false` in `agents/openai.yaml` |
| Invoke | `/picky` | mention `$picky` in your prompt |

Picky has no hooks, scripts, dependencies, telemetry, or configuration changes.

`SKILL.md` holds the single canonical instruction body and only standard Agent Skills frontmatter (`name`, `description`, `metadata`). Platform-specific settings live in `agents/`. Codex reads `agents/openai.yaml` directly. Claude Code has no equivalent sidecar file, so the Claude install command below merges the one line in `agents/claude-code.yaml` into the installed copy's frontmatter. A plain copy also works in Claude Code, but then the skill may be invoked automatically when its description matches.

## Install

Codex uses `SKILL.md` and `agents/openai.yaml`. Claude Code uses `SKILL.md` with the line from `agents/claude-code.yaml` merged in. The commands copy the whole folder, including this README, the changelog, and the test cases; agents do not load those unless asked.

Run the commands from the folder that contains `picky`. Each command creates the destination folder itself and copies the contents of `picky` into it, so a nested `picky/picky` folder cannot appear. If the destination already exists, the command stops and copies nothing. To update an existing installation, remove or rename it first, then run the command again.

Claude Code (personal skills; for a single project, set the destination to `<project>/.claude/skills/picky`). The command copies the folder, then merges the Claude-only line into the copy's frontmatter:

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $dst = "$HOME\.claude\skills\picky"
  if (Test-Path -LiteralPath $dst) { throw "$dst already exists. Remove or rename it first; nothing was copied." }
  New-Item -ItemType Directory -Path $dst | Out-Null
  Copy-Item -Path .\picky\* -Destination $dst -Recurse
  $extra = (Get-Content .\picky\agents\claude-code.yaml | Where-Object { $_.Trim() -and $_ -notmatch '^\s*#' }) -join "`n"
  $skill = [IO.File]::ReadAllText((Resolve-Path .\picky\SKILL.md))
  [IO.File]::WriteAllText("$dst\SKILL.md", ($skill -replace '(?s)^(---\n.*?)(\n---\n)', "`$1`n$extra`$2"))
}
```

```sh
dst="$HOME/.claude/skills/picky"
mkdir -p "$(dirname "$dst")"
if mkdir "$dst"; then
  cp -R picky/. "$dst"/ &&
  awk 'NR==FNR { if ($0 !~ /^#/ && NF) x = x $0 "\n"; next } /^---$/ && ++n == 2 { printf "%s", x } { print }' \
    picky/agents/claude-code.yaml picky/SKILL.md > "$dst/SKILL.md"
else
  echo "Could not create $dst (it may already exist). Remove or rename it first; nothing was copied." >&2
fi
```

Codex (`$CODEX_HOME/skills`, default `~/.codex/skills`):

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME\.codex" }
  $dst = "$codexHome\skills\picky"
  if (Test-Path -LiteralPath $dst) { throw "$dst already exists. Remove or rename it first; nothing was copied." }
  New-Item -ItemType Directory -Path $dst | Out-Null
  Copy-Item -Path .\picky\* -Destination $dst -Recurse
}
```

```sh
dst="${CODEX_HOME:-$HOME/.codex}/skills/picky"
mkdir -p "$(dirname "$dst")"
if mkdir "$dst"; then
  cp -R picky/. "$dst"/
else
  echo "Could not create $dst (it may already exist). Remove or rename it first; nothing was copied." >&2
fi
```

Restart the agent session after installing so the skill list is reloaded.

## Usage

Picky never activates on its own in v0.1.0. Invoke it at the start of a task where cost could scale with data size, repetition, or iteration:

- Claude Code: run `/picky`, then give the task.
- Codex: include `$picky` in the prompt, for example `Use $picky to summarize error rates in logs/requests.jsonl.`

Once invoked, its instructions stay in context for the rest of the session.

## Current status

- v0.1.0 is a research prototype.
- Its design comes from a read-only analysis of local Claude Code and Codex session transcripts. That analysis did not test Picky itself.
- A four-run feasibility pilot is designed (cases P1 and N1 in `tests/cases.md`) but has not been run.
- There is no evidence yet that Picky changes agent behavior or reduces total cost.

## Limitations

- **No measured savings.** On some tasks Picky may increase cost, for example when a script needs debugging or an extra call is spent deciding.
- **Instruction only.** Nothing enforces or measures its behavior; results depend on model judgment.
- **On-demand only.** It helps only when someone remembers to invoke it.
- **Defers to everything.** In environments with mandatory or conflicting rules, such as rules that require invoking skills, its effect may be nil.
- **Overlap.** It overlaps in spirit with existing guidance such as targeted search and sandboxed computation. It is meant to complement that guidance, not repeat it.
- **Context cost.** When invoked, the skill text (about 175 tokens of instructions, estimated) stays in context for the rest of the session.
- **Untested platforms.** It has not been run on either platform.

## Repository layout

```
SKILL.md                 the skill: standard frontmatter, canonical body
agents/openai.yaml       Codex on-demand policy
agents/claude-code.yaml  Claude Code on-demand setting, merged at install
README.md
CHANGELOG.md
LICENSE
tests/cases.md        manual evaluation cases, positive and negative
```

## License

MIT. See `LICENSE`.

# Picky

**Caveman saves words. Picky saves work.**

Picky is an agent skill for Claude Code and Codex. It asks the agent to notice when the approach it is about to take will cost more as the input grows, as steps repeat, or as attempts pile up, and to switch to a cheaper approach only when the cheaper result can be checked to be equally correct.

Version 0.1.2. Experimental. See the [evaluation results](tests/startup-audit/RESULTS.md) for observed outcomes and limits.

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
| Explicit-invocation setting | `disable-model-invocation: true` from `agents/claude-code.yaml`, merged into the installed `SKILL.md` | `policy.allow_implicit_invocation: false` in `agents/openai.yaml` |
| Invoke | `/picky` | mention `$picky` in your prompt |

Picky has no hooks, scripts, dependencies, telemetry, or configuration changes.

`SKILL.md` holds the single canonical instruction body and only standard Agent Skills frontmatter (`name`, `description`, `metadata`). Platform-specific settings live in `agents/`. The Codex installers place `agents/openai.yaml` alongside the skill. The Claude Code installers merge the setting from `agents/claude-code.yaml` into the installed copy's frontmatter. A plain copy omits that Claude Code setting and may be eligible for automatic invocation.

## Install

The commands install the skill and its license. The Codex commands also install `agents/openai.yaml`. The Claude Code commands merge the setting from `agents/claude-code.yaml` into the installed `SKILL.md`.

Use the manual installers for explicit invocation on both platforms. The Skills CLI (tested with `skills@1.9.0`) preserves the Codex sidecar but leaves the Claude Code setting unmerged in the shared skill, so its one-command install does not provide the intended setup.

Run the commands from the folder that contains `picky`. If the destination already exists, the command stops before changing it. To update an existing installation, remove or rename it first, then run the command again.

Claude Code (personal skills). For a single project, set the destination to `<project>/.claude/skills/picky`.

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $dst = "$HOME\.claude\skills\picky"
  if (Test-Path -LiteralPath $dst) { throw "$dst already exists. Remove or rename it first; nothing was copied." }
  $policy = Get-Content -LiteralPath .\picky\agents\claude-code.yaml |
    Where-Object { $_ -ceq 'disable-model-invocation: true' }
  $skill = [IO.File]::ReadAllText((Resolve-Path -LiteralPath .\picky\SKILL.md).Path).Replace("`r`n", "`n")
  $pattern = '(?s)\A---\n(?<header>.*?)(?<closing>\n---)(?=\n|\z)'
  $frontmatter = [regex]::Match($skill, $pattern)
  if (@($policy).Count -ne 1 -or !$frontmatter.Success -or
      $frontmatter.Groups['header'].Value -cmatch '(?m)^disable-model-invocation\s*:') {
    throw 'Could not set disable-model-invocation in the Claude Code skill frontmatter.'
  }
  $installed = $skill.Insert($frontmatter.Groups['closing'].Index, "`n$policy")
  New-Item -ItemType Directory -Path $dst | Out-Null
  Copy-Item -LiteralPath .\picky\LICENSE -Destination $dst
  [IO.File]::WriteAllText("$dst\SKILL.md", $installed)
  $header = [regex]::Match([IO.File]::ReadAllText("$dst\SKILL.md"), $pattern).Groups['header'].Value
  if ($header -cnotmatch '(?m)^disable-model-invocation: true$') {
    throw 'The installed Claude Code skill is missing disable-model-invocation: true.'
  }
}
```

```sh
(
  set -e
  dst="$HOME/.claude/skills/picky"
  installed=$(awk '
    { sub(/\r$/, "") }
    NR == FNR { if ($0 == "disable-model-invocation: true") policy = $0; next }
    FNR == 1 && $0 != "---" { exit 1 }
    !closed && /^disable-model-invocation[[:space:]]*:/ { exit 1 }
    FNR > 1 && !closed && $0 == "---" {
      if (!policy) exit 1
      print policy
      closed = 1
    }
    { print }
    END { if (!closed) exit 1 }
  ' picky/agents/claude-code.yaml picky/SKILL.md) || {
    printf '%s\n' 'Could not set disable-model-invocation in the Claude Code skill frontmatter.' >&2
    exit 1
  }
  mkdir -p "$(dirname "$dst")"
  mkdir "$dst"
  cp picky/LICENSE "$dst"/
  printf '%s\n' "$installed" > "$dst/SKILL.md"
  awk '
    NR == 1 && $0 != "---" { exit 1 }
    NR > 1 && $0 == "---" { closed = 1; exit }
    $0 == "disable-model-invocation: true" { count++ }
    END { if (!closed || count != 1) exit 1 }
  ' "$dst/SKILL.md" || {
    printf '%s\n' 'The installed Claude Code skill is missing disable-model-invocation: true.' >&2
    exit 1
  }
)
```

Codex (`$CODEX_HOME/skills`, default `~/.codex/skills`):

```powershell
& {
  $ErrorActionPreference = 'Stop'
  $codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { "$HOME\.codex" }
  $dst = "$codexHome\skills\picky"
  if (Test-Path -LiteralPath $dst) { throw "$dst already exists. Remove or rename it first; nothing was copied." }
  New-Item -ItemType Directory -Path $dst | Out-Null
  New-Item -ItemType Directory -Path "$dst\agents" | Out-Null
  Copy-Item -LiteralPath .\picky\agents\openai.yaml -Destination "$dst\agents"
  Copy-Item -LiteralPath .\picky\LICENSE,.\picky\SKILL.md -Destination $dst
}
```

```sh
(
  set -e
  dst="${CODEX_HOME:-$HOME/.codex}/skills/picky"
  if [ -e "$dst" ] || [ -L "$dst" ]; then
    printf '%s\n' "$dst already exists. Remove or rename it first; nothing was copied." >&2
    exit 1
  fi
  mkdir -p "$(dirname "$dst")"
  mkdir "$dst"
  mkdir "$dst/agents"
  cp picky/agents/openai.yaml "$dst/agents"/
  cp picky/LICENSE picky/SKILL.md "$dst"/
)
```

Restart the agent session after installing so the skill list is reloaded.

## Usage

The manual installers configure Picky for explicit invocation. This is the intended behavior. Automatic activation has not been tested in live Claude Code or Codex sessions. Invoke Picky at the start of a task where cost could scale with data size, repetition, or iteration:

- Claude Code: run `/picky`, then give the task.
- Codex: include `$picky` in the prompt, for example `Use $picky to summarize error rates in logs/requests.jsonl.`

Invocation makes the instructions available to the agent. Their retention across context compaction or session changes depends on the host.

## Current status

- Picky remains a research prototype. The original four-run pilot (P1 and N1 in [tests/cases.md](tests/cases.md)) remains unrun.
- In one Claude Code startup synchronization audit, v0.1.1 used **20.1% fewer raw processed tokens** and **17.2% less active time** than the native run. All three conditions passed. The native agent also found an efficient solution, and the avoidance-first candidate used the same strategy as v0.1.1.
- One run per condition, fixed order, different cache states, and different verification work leave the cause and generality of those differences unresolved. The [evaluation results](tests/startup-audit/RESULTS.md) include the earlier inconclusive and negative findings and instructions for reproducing the fixture.

## Limitations

- **General savings unestablished.** Added instructions, verification, and rework can increase total cost. Raw processed tokens count cache reads and writes equally and do not estimate billed cost.
- **Instruction only.** Nothing enforces or measures its behavior; results depend on model judgment.
- **Designed for explicit invocation.** The intended workflow depends on someone choosing when to invoke it.
- **Defers to everything.** In environments with mandatory or conflicting rules, such as rules that require invoking skills, its effect may be nil.
- **Overlap.** It overlaps in spirit with existing guidance such as targeted search and sandboxed computation. It is meant to complement that guidance, not repeat it.
- **Context cost.** Loading the skill adds its instructions to context. The exact cost and retention depend on the host and model.
- **Limited activation evidence.** A captured Claude Code request verified native `/picky` invocation. Native Codex invocation and suppression of automatic activation on either host remain unverified.

## Repository layout

```
SKILL.md                 the skill: standard frontmatter, canonical body
agents/openai.yaml       Codex on-demand policy
agents/claude-code.yaml  Claude Code on-demand setting, merged at install
README.md
CHANGELOG.md
LICENSE
tests/cases.md          manual evaluation cases, positive and negative
tests/startup-audit/   results, reproducible fixture and grader, archived candidate
```

## License

MIT. See `LICENSE`.

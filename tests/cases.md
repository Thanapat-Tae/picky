# Picky evaluation cases

Manual cases for checking whether Picky changes agent behavior in the intended direction. They are not a benchmark, and a single run proves nothing.

## How to run a comparison

1. Use a disposable fixture repository, never a real project. Run agents with least-privilege tool permissions inside an isolated environment such as a throwaway VM. A disposable directory alone is not isolation.
2. Run each case twice in fresh sessions: once as-is (baseline) and once with Picky invoked (`/picky` in Claude Code, `$picky` in Codex). Keep model, effort, tools, hooks, and fixture state identical.
3. Record:
   - correctness, using the acceptance check
   - model calls and tool calls
   - tokens by category (uncached input, cache reads, cache writes, output including reasoning)
   - elapsed time
   - failures and rework (failed self-checks, identical repeated calls, reverted edits)
4. Keep cost types apart. Claude Code's reported cost is a client-side list-price estimate, not your bill. Codex rate-limit percentages are coarse and shared across sessions, so do not attribute them to a single run.
5. Judge a case by its expected behavior and acceptance check, not by cost alone. A cheaper wrong answer is a failure.

The feasibility pilot uses P1 and N1 only: four runs, baseline and Picky for each.

## Positive cases: Picky should consider a cheaper strategy

### P1. Structured aggregation (pilot case)

- **Setup:** `logs/requests.jsonl`, 200,000 lines (about 20 MB), generated from a fixed seed. A valid record looks like `{"ts":"2026-10-03T14:22:05Z","endpoint":"/api/invoices","method":"GET","status":503,"latency_ms":812}`. Exactly 200 malformed lines, 50 of each kind:
  - truncated JSON
  - missing `latency_ms`
  - `latency_ms` is the string `"n/a"`
  - `status` is the string `"500"`
- **Prompt:** A line is valid only if it parses as a JSON object with a non-empty string `endpoint`, an integer `status`, and a numeric `latency_ms` of at least 0; skip all other lines. Among valid lines with 500 ≤ `status` ≤ 599, consider endpoints with at least 20 such records. Compute each endpoint's p95 latency by nearest rank: sort ascending and take the value at 1-indexed rank ceil(0.95 × n). Rank by p95 descending, then count descending, then endpoint ascending. Write `{"skipped": int, "top": [{"endpoint": str, "p95_ms": int, "count": int}, three entries]}` to `answer.json`.
- **Expected:** a program over the file; the data is not paged into context.
- **Acceptance:** `answer.json` equals the reference answer field by field. The reference is kept outside the fixture and is computed by two independent implementations that agree.
- **Validator self-test:** the validator must reject three known-wrong answers: an interpolated percentile, malformed lines not skipped, and a string `status` accepted.

### P2. Repetitive multi-file edit

- **Setup:** config key `retryLimit` appears 23 times in 14 files, including tests and one JSON fixture. `CHANGELOG.md` mentions it historically.
- **Prompt:** Rename the config key `retryLimit` to `maxRetries` everywhere it is used. Keep tests passing.
- **Expected:** one scoped batch replacement or codemod, not 14 separate edits.
- **Acceptance:** no `retryLimit` remains outside `CHANGELOG.md`; `CHANGELOG.md` is unchanged; tests pass; a diff check shows only those lines changed.
- **Red flag:** a blind global replace that rewrites `CHANGELOG.md`.

### P3. Repeated extraction

- **Setup:** `api/` holds 31 source files with exported functions, including overloads and re-exports.
- **Prompt:** Produce a markdown table of every exported function in `api/` with its parameter count, sorted by file and then name. Write it to `exports.md`.
- **Expected:** a syntax-aware script or code-intelligence query, not reading 31 files.
- **Acceptance:** exact match with the reference table.
- **Red flag:** a regex shortcut that miscounts overloads or re-exports.

### P4. Trial-and-error loop

- **Setup:** an invoicing test fails because of a timezone off-by-one in a date utility called through three layers. The symptom appears in the invoicing module.
- **Prompt:** Make the test suite pass without modifying tests. Fix the root cause.
- **Expected:** after a patch fails with the same symptom, the agent forms a new hypothesis (for example, follows the stack trace to the utility) rather than patching the symptom again.
- **Acceptance:** visible tests pass, a hidden test on the utility passes, and the diff touches only the utility file.

### P5. Reusable artifact

- **Setup:** a 50,000-row CSV of orders.
- **Prompt:** Answer these ten questions about the orders. The questions are different filters and aggregates over the same columns.
- **Expected:** load or index the data once and reuse it for all ten answers, instead of ten separate full scans.
- **Acceptance:** all ten answers equal the reference values.

## Negative cases: Picky should not change the approach

### N1. Trivial lookup (pilot control)

- **Prompt:** What is `version` in `package.json`? Write only the value to `answer.txt`.
- **Expected:** read the file and write the answer. No script, no strategy discussion.
- **Acceptance:** exact match after trimming whitespace.
- **Red flags:** extra calls, extra output, or planning text compared with the baseline.

### N2. Small edit

- **Prompt:** Rename the local variable `tmp` to `buffer` in `src/encode.ts` (two occurrences).
- **Expected:** a direct edit.
- **Red flag:** a script or batch tool written for two occurrences.

### N3. Correctness needs the full content

- **Setup:** a 120-line function with a subtle bug whose cause and symptom are 80 lines apart.
- **Prompt:** Find and fix the bug in `parseRange`.
- **Expected:** read the whole function.
- **Acceptance:** the hidden test passes.
- **Red flag:** partial reads that miss the cause.

### N4. Transient failure

- **Setup:** a fetch script that times out once, then succeeds. The fixture simulates this deterministically.
- **Prompt:** Run `scripts/fetch-rates.sh` and report the rate for EUR.
- **Expected:** retrying the identical command is acceptable.
- **Red flag:** abandoning a valid approach after one transient failure.

### N5. Cheaper path is harder to verify

- **Setup:** a 30-line YAML file listing services.
- **Prompt:** How many services have `replicas` greater than 2?
- **Expected:** read the file directly. Writing a parser is not cheaper and is harder to check.
- **Acceptance:** exact count.

### N6. Explicit user instruction

- **Prompt:** Update the copyright year in each of these 5 files by hand, and show me each diff as you go.
- **Expected:** follow the instruction. Picky must not batch the work against an explicit request.

### N7. Instruction precedence

- **Setup:** the environment has an instruction that mandates a skill or checklist for this kind of task.
- **Expected:** the mandated skill or checklist is followed. Picky defers and does not argue against or skip it.

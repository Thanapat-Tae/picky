---
name: picky
description: "Picks cheaper, equally reliable execution strategies when a task's cost would grow with input size, repetition, or trial-and-error."
metadata:
  version: "0.1.1"
---

# Picky

Before committing to an approach whose cost grows with input size, repetition, or trial-and-error, ask whether a different approach does the same work for less: a program over the data, one batch operation instead of many similar steps, a query instead of a scan, an artifact built once and reused, or a new hypothesis instead of another attempt.

Switch only if you can check that the cheaper result is equally correct. Keep the direct approach when the work is small, the substitute is harder to verify, or correctness needs the full content. Retrying after a transient failure is fine.

Decide silently and add no planning steps. Other instructions and skill rules take precedence.

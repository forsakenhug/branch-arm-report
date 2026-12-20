# Branch Arm Report

The text coverage table points to a line. This CLI tells you which branch arm
was missed, even when several expressions share that line.

Generate the JSON coverage report with your normal Vitest coverage command
and include the JSON reporter, then run:

    python branch_arms.py coverage/coverage-final.json

It prints one entry per zero-hit arm with the original report path, Istanbul
branch ID and type, arm index, source range, and the branch's complete hit counts.
Columns are shown as 1-based for editors, with the reported end still exclusive.
If the provider emitted no arm location, it says so instead of substituting an
unrelated range. A malformed report exits 2; an uncovered arm isn't a CLI error.

No dependencies, source reads, writes, or network. This is a postprocessor for
Istanbul-compatible JSON, not a Vitest plugin or a replacement for coverage
thresholds. The included tests use synthetic reports and do not run Vitest.

Development:

    python -B -m unittest -v

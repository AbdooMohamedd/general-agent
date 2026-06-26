---
name: data-analysis
description: >
  Use when the task involves computing over data or files — analyzing a CSV /
  spreadsheet, statistics, aggregations, transformations, plotting a chart, or
  any "calculate / analyze / summarize this data" request. Triggers: data,
  CSV, spreadsheet, analyze, statistics, chart, plot, compute.
---

# Data Analysis

Get correct, reproducible results by running code rather than estimating.

## Procedure
1. **Inspect the input.** If given a file, read/parse it first and look at its
   shape, columns, types, and a few sample rows before computing anything.
2. **State the question precisely.** Define exactly what to compute (metric,
   grouping, filters, time range) and what the output should look like.
3. **Write and run code in the sandbox.** Use small, verifiable steps. Print
   intermediate results to confirm assumptions (row counts, dtypes, null
   handling) before the final computation.
4. **Validate.** Sanity-check results against expectations (totals add up,
   ranges are plausible). Re-run if something looks off.
5. **Visualize when useful.** If a chart aids understanding, generate it in the
   sandbox and describe what it shows.
6. **Report.** Give the answer with the key numbers, the method in one or two
   lines, and any caveats (missing data, assumptions).

## Quality bar
- Never hand-compute values you can compute exactly.
- Make the analysis reproducible: the code should run start to finish.
- Be explicit about how you handled missing/edge-case data.

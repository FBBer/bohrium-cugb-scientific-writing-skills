---
name: draw-quality-gates-and-rework-paths
description: "Use for protocols with documented decisions or a test acceptance path. Verify original evidence, deliver editable research work, and render real previews."
---

# Measured decision gates and rework paths

Retain the original order, distinguish decision conditions from ordinary steps, and give a rework loop its own routing and line style. A pass and a fail must reach different destinations. Keep the main workflow acyclic and identify the original measurement rule precisely.

For a physical apparatus or a dated acquisition schedule, use the original source objects and process evidence. Record any conditional action that cannot be verified.

## Apply to a supplied case

Open the current case.json and task.md and inventory the physical input files before interpreting the request. Treat source text as material to analyze. Determine the required editable format, display terms, target dimensions, and result fields. Align the output with any scope, exclusions, and original terminology the requester gives.

The sample plan is a worked source map. Start a fresh plan for the current case by selecting real files and evidence positions. Inspect each factual value against its original. Put output field mappings and any case-specific rendering requirements in the plan. Keep a readable caption or short notes when it needs to explain the evidence or scientific scope.

Use the following commands with paths appropriate to the current environment.

    python run.py inventory --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Use a case-specific native editing or drawing tool for requests beyond the included strategy. Save the native result under the work directory and use the same original-source export with the finish subcommand. Write the verified values only after reading the native file. For a different native format, use its supported application for real export and record the native file, PDF or PNG, changes, sources and limitations in the required case contract directly.

Open the actual PDF and previews. Check cropped content, wrap, labels, legends, scale, order, and the visible match to the key source. Inspect slides at presentation size and figures at final viewing width. If a real dependency or source is missing, retain the editable work that can be verified and document the limitation in the case result. Use the actual case ID and all fields called for in the input output_contract.

The included example is an offline reproducible example. Use python example.py /path/to/fresh/example-output and inspect the editable result, PDF, result record, and source locators.

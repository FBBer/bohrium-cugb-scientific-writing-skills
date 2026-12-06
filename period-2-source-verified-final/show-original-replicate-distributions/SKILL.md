---
name: show-original-replicate-distributions
description: "Draw actual measured replicates with no substituted values and documented descriptive quantiles. Verify original evidence and export editable material plus genuine previews."
---

# Draw exact replicate distributions and source-defined summaries

Check group identity, units, original cell index, missingness and study order. Use only the source's exact definition of sample quartiles and extreme ends. Place the raw points at their actual x positions even when values coincide. Keep visible scale, group count and outer range.

Use the same original observation alignment for other requested chart types. If a user provides a native chart to edit, use the canonical input workbook or file and retain its unaffected elements.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

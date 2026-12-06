---
name: render-original-asymmetric-intervals
description: "Render documented estimates and asymmetric bounds with their exact original source rows. Verify original evidence and export editable material plus genuine previews."
---

# Source row intervals and a named reference

Read exact numeric estimates, interval endpoints, samples and units from the original study table. Use logarithmic spacing only when the source describes a positive ratio and gives its ticks. Preserve reported missing values meaningfully. Distinguish the named reference from interval estimates and do not infer p-values or significance.

For other chart requests, retain the same mapping from original row and measurement units to actual marks. Edit a supplied native chart in place when that is required.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

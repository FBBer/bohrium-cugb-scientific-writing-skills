---
name: trace-treatment-and-control-assignments
description: "Draw the documented experimental and control routes from original allocation and readout records. Verify original evidence and export editable material plus genuine previews."
---

# Experimental assignment and control endpoint trace

Make shared experimental conditions visible once. Match every unique sample ID to its required treatment, readout endpoint and original unit. Keep the control route visible. Check that every route has real allocations and confirm the relationship between repeat measurements and sample identity.

For an apparatus request, draw the actual equipment and named physical interfaces. For a decision workflow, use the original criterion for the gate and retain separate named outcomes.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

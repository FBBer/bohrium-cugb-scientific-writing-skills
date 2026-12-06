---
name: trace-paired-optical-measurements
description: "Prepare a safe bench diagram that maps recorded routes to the matching detector values. Verify original evidence and export editable material plus genuine previews."
---

# Trace two optical measurements through actual components

Use documented instrument and source-port identifiers. Route the common segment once and keep explicit physical direction for the sample and reference branches. Match each original detector record and its unit to exactly that measurement branch.

For an apparatus or technology workflow with other materials, distinguish actual component paths from the process and label physical interfaces and reported decision constraints. Bind all scientific units to the original.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

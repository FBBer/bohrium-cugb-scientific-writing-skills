---
name: reconstruct-a-calibrated-cross-section
description: "Reconstruct a scientific section from original boundaries, datum, and sampling coordinates. Verify original evidence and export editable material plus genuine previews."
---

# Calibrated cross-sections from exact spatial observations

Bind the original distance and depth axes before drawing. Use the recorded boundary vertices and check that neighboring boundaries do not cross. Place sample points using their actual coordinates, independently infer their plotted strata, and compare these with the original sample labels. Label units, datum and actual vertical exaggeration. Keep the vertex array in the evidence record.

When an original drawing asks for edits, retain its existing diagram objects. For conceptual or flow diagrams, use their recorded entities and directions, use native authoring for that type, and run the finish workflow.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

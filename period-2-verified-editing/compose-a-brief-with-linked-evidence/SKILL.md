---
name: compose-a-brief-with-linked-evidence
description: "Compose an editable academic briefing whose timed main route can open the evidence needed for questions. Verify original evidence and export editable material plus genuine previews."
---

# Timed academic brief with linked supporting evidence

Establish the talk objective and actual time budget. Use one claim and a specific data reference per page. Preserve quantitative axes in native charts. Keep supporting detail available through working in-deck links, add actual speaking notes, and allocate the time to the main route. Verify original sources, timings, slide relationships and a second rendering.

Honor an original slide master and retain native chart/table objects where the project requires them. For a manuscript or technical report, open the physical source and choose the original figures, table rows or passages that support the main claims.

## Work from the current source

Read the actual case.json, task.md and supplied files. Locate source facts exactly. Choose the required material and delivery format from the current task and set up a new plan. Read METHOD.md for source positions, output fields and the authored native fallback. The packaged example only demonstrates the method.

    python run.py scan --input /input --work /app/work
    python run.py build --input /input --plan /app/work/plan.json --work /app/work --out /app/output
    python run.py check --input /input --plan /app/work/plan.json --work /app/work --out /app/output

Where a different approach or a different view is warranted, edit or draw the needed native artifact and then run the source-checked finish workflow. Use the actual case ID and all required result fields. Check the actual PDF and PNG at final size, including every scientific unit, legend, font, label, link and clipping point. Document real source gaps, unavailable dependencies, and incomplete elements.

Run python example.py /path/to/fresh-folder for an offline example that produces the editable source, actual PDF and PNGs, a checked result and an original-location audit.

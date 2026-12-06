# Exact material and output locations

A locator gives a file and either a path array through JSON, a logical CSV or XLSX row and column, one uniquely matched original table row, a physical PDF page and clip, or a text line. Use is or has to verify an expected value or quoted passage. Inspect actual source files and record the original references and scope for the current case.

Match output.fields with the case's required keys. Use #id, #status, #editable, #pdf, #preview, #facts, #evidence, #source, #files, #notes, #page_count and #title. For a prose output contract, specify output.schema with its actual required keys. The real artifacts and input hashes are preserved in inspection.json.

When the current request calls for other methods, author the actual editable material under the work folder. For the supported extension, set draft to the work-relative filename and evidence to exact records with element and locators. Fill checked_facts only after independently verifying the original claims. Use run.py finish to create and audit the actual previews. If the supplied native format differs, open its proper authoring software and provide the actual output contract, evidence and editable file with a genuine preview.

Use Python 3.10 or later and the listed dependencies. Inkscape can render native SVG with full font shaping; CairoSVG supplies an alternative. LibreOffice renders the actual PowerPoint slides. Font selection must cover the source script and the physical units.

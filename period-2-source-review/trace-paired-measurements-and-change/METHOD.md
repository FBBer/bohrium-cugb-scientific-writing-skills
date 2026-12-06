# Evidence and delivery

## Source positions

Use a file with select for a JSON pointer, row and column (or a unique where key) for tabular data, line for a text passage, page and optional box for the physical PDF, pixels for a half-open raster crop, svg for an SVG ID with an optional attribute, or slide with an optional shape name for editable slides. Use contains or expected to verify an original passage or value. Use the example plan for the input shape required by the included strategy.

## Case output

The plan output.result maps exact case keys to verified metadata. Included value placeholders are $id, $status, $editable, $pdf, $png, $values, $evidence, $originals, $artifacts, $limitations, $summary and $page_count. The case schema is checked before final copies are written. If the case provides its output contract in prose, define the equivalent object schema as output.schema without losing any required field. Configure output.dpi and native name; the SVG route also supports EPS and TIFF as requested. Use an empty output directory for a fresh case. File hashes are in checks.json.

## Source-checked export for an authored native file

For the supported native format, the finish route accepts a native work-relative editable basename, an evidence array with object and source fields, and a verified object holding the actual observations observed during the manual work. Include the same output configuration. Use run.py finish with the paths used for build. This direct path also renders the native art and checks the case schema. Its claim values still require human or programmatic checks against the actual originals.

Python 3.10 or later is required. Use LibreOffice for slide PDF export and a rendering font that covers the original characters. Python dependencies are listed in requirements.txt. The example supplies synthetic material or explicitly identified teaching sources. Use current originals for any substantive new task.

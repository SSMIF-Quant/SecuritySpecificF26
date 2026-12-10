# Presentation quality-control record

- Evidence audited before authoring; current source hashes rechecked at finalization. Archived pre-validation results are excluded.
- Fresh research test run: 49 passed. Numerical chart counts and both BH adjustments independently recomputed from current tables.
- Both PPTX packages pass ZIP integrity, XML parsing, internal relationship-target and embedded-chart-data checks. Two native editable charts contain embedded XLSX data; the six-row factor table and all text are native editable objects.
- Standalone: two slides. Updated team copy: 37 slides. Only slides 34–35 render differently from the supplied deck; the other 35 slides are pixel-identical at a common rendering scale. Their original slide XML and dependent existing package parts are unchanged. Original deck SHA-256: `8559421d8d2c513755950d4c6bfc1f4263a9926715ac30f46de5c50d05d1bbea`.
- Imported and rendered both presentations through LibreOffice. Inspected both full-slide PNG previews and performed a separate visual review; corrected bullet/command spacing, explicit chart denominators, source margins and testing-family wording. Both original section title placeholders are present in XML, PDF text and the full-slide render.
- Speaker script: 625 words, about 4–5 minutes with pauses. The exact current script is embedded in the slide notes. Q&A is separate. Two slides are sufficient; optional third-slide talking points are in the notes.
- Exact slide-content inventory checked against all slide paragraphs/table cells; chart data separately checked against embedded workbooks and source counts. No unused placeholder text remains.
- All return-based findings are labeled provisional. Thirteen stock series require investigation; incomplete action coverage and two daily close discrepancies could change estimates after resolution. No prediction or trading-readiness claim is made.
- Microsoft PowerPoint is not installed here; native application testing was unavailable. Compatibility checks use valid OOXML structures, linked editable chart workbooks and successful LibreOffice import/render. PNG previews show the tested rendering.

## Package contents

`fama_french_update.pptx` is the two-slide standalone. `Quant Team Updates_Fama_French_updated.pptx` preserves the team presentation and replaces only the reserved section. Markdown files contain exact slide content, a full script/Q&A, numerical source locators and the pre-authoring evidence audit. `charts/` contains PNG/SVG chart exports and the six-row chart-data CSV. `previews/` contains the two rendered slides. The private `.build/` folder holds reproducible authoring/audit helpers and intermediate render files and is omitted from the delivery ZIP.

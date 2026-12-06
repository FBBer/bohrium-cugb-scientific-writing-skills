from pathlib import Path
import sys

original = """<svg xmlns="http://www.w3.org/2000/svg" width="181mm" height="101mm" viewBox="0 0 1000 558">
<defs><marker id="before-arrow" markerWidth="9" markerHeight="8" refX="8" refY="4" orient="auto"><path fill="#267A64" d="M 0 0 L 8 4 L 0 8 Z"/></marker></defs>
<rect id="paper" width="1000" height="558" fill="#F9FBF8"/>
<text x="48" y="70" font-family="DejaVu Sans" font-size="34" font-weight="bold" fill="#203C3B">Light treatment and seedling response</text>
<text x="49" y="119" font-family="DejaVu Sans" font-size="19" fill="#4D6864">Endpoint observation in the annotated teaching record</text>
<g id="light"><rect x="100" y="212" width="295" height="111" fill="#E8F2E9" stroke="#267A64" rx="13"/>
  <text x="247" y="274" font-family="DejaVu Sans" font-size="24" text-anchor="middle" fill="#203C3B">Light treatment</text></g>
<g id="elongation"><rect x="603" y="212" width="295" height="111" fill="#EBF1F8" stroke="#416794" rx="13"/>
  <text x="751" y="274" font-family="DejaVu Sans" font-size="24" text-anchor="middle" fill="#203C3B">Hypocotyl elongation</text></g>
<path id="sign" d="M 398 267 H 597" fill="none" stroke="#267A64" stroke-width="3.2" marker-end="url(#before-arrow)" data-from="light" data-to="elongation" data-relation="activates"/>
<g id="legend" font-family="DejaVu Sans" fill="#4D6864" font-size="18">
<line x1="110" y1="395" x2="165" y2="395" stroke="#A75C36" stroke-width="2.4"/><line x1="165" y1="388" x2="165" y2="402" stroke="#A75C36" stroke-width="2.4"/>
<text x="181" y="401">Inhibits</text><line x1="314" y1="395" x2="372" y2="395" stroke="#267A64" stroke-width="2.4"/>
<path d="M 372 395 l -12 -6 v 12 z" fill="#267A64"/><text x="393" y="401">Promotes</text></g>
<line x1="49" y1="455" x2="949" y2="455" stroke="#D6E0DB"/>
<text id="scope" x="49" y="497" font-family="DejaVu Sans" font-size="17" fill="#4D6864">Illustration of a single teaching comparison. No pathway inference is made.</text>
</svg>"""
(Path(sys.argv[1])/"canopy.svg").write_text(original,encoding="utf8")

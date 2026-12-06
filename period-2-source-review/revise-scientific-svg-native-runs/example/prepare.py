from pathlib import Path
import sys

original = """<svg xmlns="http://www.w3.org/2000/svg" width="181mm" height="100mm" viewBox="0 0 1000 550">
<rect id="paper" width="1000" height="550" fill="#F9FBF8"/>
<text id="main-title" x="48" y="66" font-family="DejaVu Sans" font-size="34" font-weight="bold" fill="#203C3B">Sample handling record</text>
<text x="49" y="110" font-family="DejaVu Sans" font-size="19" fill="#4D6864">Collection, preparation and assignment of the retained sample</text>
<path id="main-flow" d="M 233 287 H 357 M 642 287 H 761" fill="none" stroke="#267A64" stroke-width="3"/>
<path id="arrowheads" d="M 357 287 l -13 -6 v 12 z M 761 287 l -13 -6 v 12 z" fill="#267A64"/>
<g id="collector"><rect x="52" y="235" width="180" height="104" rx="10" fill="#E8F2E9" stroke="#267A64"/>
<text x="142" y="294" text-anchor="middle" font-family="DejaVu Sans" fill="#203C3B" font-size="23">Collector</text></g>
<rect id="sampling-frame" x="357" y="235" width="285" height="104" rx="10" fill="#EBF1F8" stroke="#416794"/>
<text id="duration" x="403" y="294" xml:space="preserve" font-family="DejaVu Sans" fill="#203C3B" font-size="23"><tspan>Sampling </tspan><tspan font-weight="bold" fill="#416794">15</tspan><tspan> s</tspan></text>
<rect id="storage-frame" x="762" y="235" width="185" height="104" rx="10" fill="#F3ECE2" stroke="#A75C36"/>
<text id="archive" x="854" y="294" text-anchor="middle" font-family="DejaVu Sans" fill="#203C3B" font-size="23">Archive A</text>
<line x1="49" y1="465" x2="950" y2="465" stroke="#D6E0DB"/>
<text id="scope" x="49" y="500" font-family="DejaVu Sans" font-size="17" fill="#4D6864">Training record. The incoming project specifies the two text corrections.</text>
</svg>"""
(Path(sys.argv[1])/"sample-record.svg").write_text(original,encoding="utf8")

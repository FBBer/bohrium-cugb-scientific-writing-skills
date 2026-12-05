"""Build a paper presentation or a timed audience-specific research briefing with editable notes."""

from slidecraft import *


def compose(root, out, p, ev, timed):
    if p.get("template"):
        ev.bind(
            "target-template",
            {"file": p["template"], "original_asset": True},
            "original presentation template",
        )
    pr = (
        Presentation(original(root, p["template"]))
        if p.get("template")
        else Presentation()
    )
    clear_slides(pr)
    log = []
    elapsed = 0
    pages = p["pages"]
    if not pages:
        raise ValueError("No slides selected")
    if p.get("page_count") and len(pages) != p["page_count"]:
        raise ValueError("Requested slide count differs")
    if timed and not p.get("audience"):
        raise ValueError("Identify the audience from the brief")
    for i, item in enumerate(pages, 1):
        key = "slide-" + str(i)
        references = item["source"]
        source(ev, key, references, "page claim")
        sl = add_page(pr, item)
        body = item.get("body", "")
        visual = item.get("visual", {})
        kind = visual.get("kind")
        scope = item.get("boundary", "")
        use_figure = kind in ("paper-figure", "table")
        if visual and not use_figure:
            raise ValueError(
                "Unsupported visual kind: use the original figure, a native table, or a case-specific native object"
            )
        if use_figure:
            rect = visual.get("rect", [0.055, 0.24, 0.535, 0.51])
            notesrect = item.get("body_rect", [0.632, 0.265, 0.306, 0.405])
            if kind == "paper-figure":
                crop(pr, sl, root, ev, key + "-figure", visual, rect)
                if visual.get("caption_source"):
                    source(
                        ev,
                        key + "-caption",
                        visual["caption_source"],
                        "original caption",
                    )
            else:
                table(pr, sl, ev, key + "-table", visual, rect)
            if visual.get("label"):
                label(
                    pr,
                    sl,
                    [rect[0], rect[1] + rect[3] + 0.013, rect[2], 0.08],
                    visual["label"],
                    "Evidence caption",
                    12,
                    MUTED,
                )
        else:
            notesrect = item.get("body_rect", [0.09, 0.265, 0.79, 0.36])
        if body:
            label(
                pr,
                sl,
                notesrect,
                body,
                "Evidence interpretation",
                item.get("body_size", 20),
                INK,
            )
        for j, card in enumerate(item.get("details", [])):
            if use_figure:
                raise ValueError(
                    "Use separate space or a separate page for extra evidence alongside a figure"
                )
            source(
                ev,
                key + "-detail-" + str(j),
                card["source"],
                "speaker-visible observation",
            )
            x, y, w, h = card["rect"]
            label(
                pr,
                sl,
                [x, y, w, h * 0.43],
                card["value"],
                "Observation " + str(j + 1),
                card.get("value_size", 25),
                TEAL,
                True,
            )
            label(
                pr,
                sl,
                [x, y + h * 0.49, w, h * 0.50],
                card["label"],
                "Observation meaning " + str(j + 1),
                card.get("label_size", 15),
                MUTED,
            )
        if scope:
            label(
                pr,
                sl,
                [0.085, 0.80, 0.83, 0.078],
                scope,
                "Interpretation limit",
                13,
                TEAL,
                True,
            )
        refline = item.get("credit", locators(references))
        label(pr, sl, [0.075, 0.92, 0.86, 0.053], refline, "Source locator", 10, MUTED)
        narrative = item["notes"].strip()
        if not narrative:
            raise ValueError("Supply a real spoken note per slide")
        duration = int(item.get("seconds", 0))
        if timed and duration <= 0:
            raise ValueError("Nonpositive time allocation")
        begin = elapsed
        elapsed += duration
        if timed:
            intro = f"{p['audience']} | {begin // 60}:{begin % 60:02}–{elapsed // 60}:{elapsed % 60:02}\n"
            if item.get("transition"):
                narrative += "\n" + item["transition"]
        else:
            intro = ""
        if item.get("question"):
            narrative += "\nQ&A · " + item["question"]
        if scope:
            narrative += "\n" + scope
        notes(sl, intro + narrative + "\n" + locators(references))
        log.append(
            {
                "page": i,
                "claim": item["claim"],
                "layout": sl.slide_layout.name,
                "start_s": begin,
                "end_s": elapsed,
                "source": references,
                "visual_kind": kind,
                "speaker_notes": True,
            }
        )
    if timed:
        budget = int(p["budget_seconds"])
        if elapsed > budget or (p.get("exact_time", False) and elapsed != budget):
            raise ValueError(f"Talk uses {elapsed}s for a {budget}s slot")
    pr.save(out)
    return {
        "audience": p.get("audience"),
        "seconds": elapsed,
        "budget": p.get("budget_seconds"),
        "pages": log,
    }


def paper(root, out, p, ev):
    return compose(root, out, p, ev, False)


def briefing(root, out, p, ev):
    return compose(root, out, p, ev, True)

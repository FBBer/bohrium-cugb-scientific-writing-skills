"""Invert validated references so clicking a source locator lists every affected object."""
from collections import defaultdict

def reverse_index(sources):
    by_location = defaultdict(set)
    for item in sources:
        if item.get("file") and item.get("loc"):
            by_location[(item["file"], item["loc"], item.get("sha256"))].add(item["object"])
    return [{"file": name, "location": loc, "source_sha256": sha, "objects": sorted(used)}
            for (name, loc, sha), used in sorted(by_location.items())]

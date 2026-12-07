#!/usr/bin/env python3
"""Check metadata for a scoped creative asset handoff, including dependencies."""
import argparse
from collections import deque
from datetime import date
import json
from pathlib import Path
import re
import sys

IDENTIFIER = re.compile(r"[a-z0-9][a-z0-9.-]{0,63}")
DAY = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")
MAX_BYTES = 524288
MAX_ASSETS = 400
METADATA = {"ordinary", "restricted", "unknown"}
OPERATIONS = {"archive", "reuse"}
GRANT = {"allowed", "denied", "unknown"}


def exact(value, fields, name):
    if not isinstance(value, dict) or set(value) != set(fields):
        raise ValueError(f"{name}: missing or unexpected fields")


def ident(value):
    if not isinstance(value, str) or not IDENTIFIER.fullmatch(value):
        raise ValueError("Use short opaque IDs, never file paths, names or URLs")
    return value


def day(value):
    if not isinstance(value, str) or not DAY.fullmatch(value):
        raise ValueError("Date must be YYYY-MM-DD")
    return date.fromisoformat(value)


def ids(value, limit):
    if not isinstance(value, list) or len(value) > limit:
        raise ValueError(f"Expected an ID list of up to {limit} items")
    items = [ident(x) for x in value]
    if len(set(items)) != len(items):
        raise ValueError("Duplicate ID in a list")
    return sorted(items)


def enum(value, options):
    if not isinstance(value, str) or value not in options:
        raise ValueError("Invalid enum value")
    return value


def assess(data):
    exact(data, ("schema", "plan", "assets"), "Manifest")
    if type(data["schema"]) is not int or data["schema"] != 1:
        raise ValueError("Expected schema version 1")
    plan = data["plan"]
    exact(plan, ("operation", "recipient", "channel", "market", "start", "end", "roots"), "Plan")
    action = enum(plan["operation"], OPERATIONS)
    scope = tuple(ident(plan[field]) for field in ("recipient", "channel", "market"))
    start, end = day(plan["start"]), day(plan["end"])
    if start >= end:
        raise ValueError("Expected a nonempty plan window")
    roots = ids(plan["roots"], MAX_ASSETS)
    if not roots:
        raise ValueError("Select at least one root")
    assets = data["assets"]
    if not isinstance(assets, list) or not 1 <= len(assets) <= MAX_ASSETS:
        raise ValueError("Expected 1–400 assets")
    graph = {}
    for row in assets:
        exact(row, ("id", "revision", "availability", "classification", "dependencies", "reviews"), "Asset")
        key, revision = ident(row["id"]), ident(row["revision"])
        if key in graph:
            raise ValueError("Asset IDs must be unique")
        classification = enum(row["classification"], METADATA)
        available = enum(row["availability"], {"present", "missing", "unknown"})
        dependencies = ids(row["dependencies"], MAX_ASSETS)
        reviews = row["reviews"]
        if not isinstance(reviews, list) or len(reviews) > 20:
            raise ValueError("Expected at most 20 reviews per asset")
        issues = []
        if classification != "ordinary":
            issues.append("classification-not-cleared")
        if available != "present":
            issues.append("asset-not-confirmed-present")
        cover = False
        notes = set()
        for grant in reviews:
            exact(grant, ("id", "revision", "operation", "recipient", "channel", "market", "start", "end", "decision"), "Review")
            name = ident(grant["id"])
            if name in notes:
                raise ValueError("Review IDs must be unique per asset")
            notes.add(name)
            ver = ident(grant["revision"])
            op = enum(grant["operation"], OPERATIONS)
            target = tuple(ident(grant[field]) for field in ("recipient", "channel", "market"))
            left, right = day(grant["start"]), day(grant["end"])
            if left >= right:
                raise ValueError("Expected a nonempty review window")
            decision = enum(grant["decision"], GRANT)
            if op != action or target != scope or ver != revision:
                continue
            if left >= end or right <= start:
                continue
            if decision == "denied":
                issues.append("denial-overlaps-plan")
            if decision == "allowed" and left <= start and end <= right:
                cover = True
        if not cover:
            issues.append("no-exact-review-for-full-window")
        graph[key] = (dependencies, sorted(set(issues)))
    result = []
    for root in roots:
        blockers = []
        queue = deque([(root, [root])])
        seen = {root}
        while queue:
            key, path = queue.popleft()
            if key not in graph:
                blockers.append({"asset": key, "via": path, "issues": ["missing-inventory-record"]})
                continue
            dependencies, issues = graph[key]
            if issues:
                blockers.append({"asset": key, "via": path, "issues": issues})
            for child in dependencies:
                if child not in seen:
                    seen.add(child)
                    queue.append((child, path + [child]))
        result.append({"root":root, "status":"HOLD" if blockers else "REVIEW",
                       "assets_in_scope":len(seen), "blockers":sorted(blockers,key=lambda x:x["asset"])})
    return {"schema":1, "plan":{**plan,"roots":roots},
            "status":"HOLD" if any(x["blockers"] for x in result) else "REVIEW",
            "roots":result,"files_read":False}


def unique(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON field")
        result[key] = value
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    args = parser.parse_args()
    try:
        with args.manifest.open("rb") as stream:
            raw = stream.read(MAX_BYTES+1)
        if len(raw) > MAX_BYTES:
            raise ValueError("Input exceeds 512 KiB")
        report = assess(json.loads(raw.decode("utf-8"), object_pairs_hook=unique))
        print(json.dumps(report, indent=2, sort_keys=True))
        return 2 if report["status"] == "HOLD" else 0
    except (OSError, ValueError, RecursionError) as error:
        print("Error: " + ("Could not read manifest" if isinstance(error, OSError) else str(error)), file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())

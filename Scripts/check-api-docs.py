#!/usr/bin/env python3
"""Require documentation on source-authored public symbols in the six SDK modules.

Consumes fresh `swift package dump-symbol-graph --minimum-access-level public`
output. Synthesized declarations without a source location, imported framework
symbols, the empty AppIntents placeholder and internal evaluation targets are
outside this authored SDK API check. Nonempty comments are a coverage check,
not a substitute for reviewing their accuracy or building DocC with strict links.
"""
import argparse
import json
import re
from pathlib import Path
from urllib.parse import unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
MODULES = tuple("LocalAgentKit" + suffix for suffix in
                ("Core", "Runtime", "Providers", "Tools", "SwiftUI", "Testing"))


def audit(graph_directory, source_root=ROOT / "Sources", modules=MODULES):
    """Return module counts and diagnostics without building or modifying sources."""
    counts = {}
    problems = []
    for module in modules:
        primary = graph_directory / (module + ".symbols.json")
        if not primary.is_file():
            problems.append(f"Missing public symbol graph: {primary.name}")
            continue
        paths = [primary, *sorted(graph_directory.glob(module + "@*.symbols.json"))]
        authored = {}
        for path in paths:
            graph = json.loads(path.read_text())
            if graph.get("module", {}).get("name") != module:
                problems.append(f"Unexpected module identity in {path.name}")
                continue
            for symbol in graph["symbols"]:
                location = symbol.get("location")
                if location is None:
                    continue
                uri = urlparse(location["uri"])
                if uri.scheme != "file":
                    continue
                source = Path(unquote(uri.path))
                if not source.is_relative_to(source_root / module):
                    continue
                if symbol.get("accessLevel") not in ("public", "open"):
                    continue
                key = symbol["identifier"]["precise"]
                documented = any(line.get("text", "").strip()
                                 for line in symbol.get("docComment", {}).get("lines", []))
                previous = authored.get(key)
                if previous is None or documented:
                    authored[key] = (documented, source, location, symbol)
        counts[module] = (sum(item[0] for item in authored.values()), len(authored))
        if not authored:
            problems.append(f"No source-authored public symbols found for {module}")
        for documented, source, location, symbol in authored.values():
            if not documented:
                line = location["position"]["line"] + 1
                name = ".".join(symbol.get("pathComponents", [symbol["names"]["title"]]))
                problems.append(f"{source}:{line}: missing API documentation for {name}")
    return counts, problems


def audit_curation(graph_directory, catalog_root=ROOT / "Documentation",
                   source_root=ROOT / "Sources", modules=MODULES):
    """Require authored top-level API entries in each module's Topics section.

    Members remain navigable through their parent symbols. Strict DocC conversion
    separately validates that the authored references actually resolve.
    """
    counts, problems = {}, []
    for module in modules:
        landing = catalog_root / (module + ".docc") / (module + ".md")
        if not landing.is_file():
            problems.append("Missing module landing page: " + module)
            continue
        text = landing.read_text()
        topics = text.partition("## Topics")[2]
        curated = set(re.findall(r"^- ``([^`]+)``\s*$", topics, re.MULTILINE))
        primary = graph_directory / (module + ".symbols.json")
        if not primary.is_file():
            problems.append("Missing public symbol graph: " + primary.name)
            continue
        names = set()
        for path in [primary, *sorted(graph_directory.glob(module + "@*.symbols.json"))]:
            graph = json.loads(path.read_text())
            if graph.get("module", {}).get("name") != module:
                problems.append("Unexpected module identity in " + path.name)
                continue
            for symbol in graph["symbols"]:
                parts = symbol.get("pathComponents", [])
                uri = urlparse(symbol.get("location", {}).get("uri", ""))
                if (len(parts) != 1 or uri.scheme != "file"
                        or symbol.get("accessLevel") not in ("public", "open")
                        or symbol.get("kind", {}).get("identifier") == "swift.extension"):
                    continue
                if Path(unquote(uri.path)).is_relative_to(source_root / module):
                    names.add(parts[0])
        counts[module] = len(names & curated), len(names)
        if not names:
            problems.append("No source-authored top-level API found for " + module)
        for name in sorted(names - curated):
            problems.append(f"{landing}: missing Topics entry for {name}")
    return counts, problems


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("graph_directory", type=Path)
    args = parser.parse_args()
    counts, problems = audit(args.graph_directory)
    for module, (documented, total) in counts.items():
        print(f"{module}: {documented}/{total} authored public symbols documented")
    curated, curation_problems = audit_curation(args.graph_directory)
    for module, (linked, total) in curated.items():
        print(f"{module}: {linked}/{total} authored top-level API entries curated")
    problems += curation_problems
    for problem in problems:
        print(problem)
    raise SystemExit(1 if problems else 0)

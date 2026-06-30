#!/usr/bin/env python3
"""
make_catalog.py

Generate a human-readable phenotype catalog from one or more MANIFEST.tsv files.
The catalog summarises, per cohort and per trait, which definitions, ancestries,
sexes and roles exist, how many files there are, and the case and control totals.
It also emits a Mermaid taxonomy that renders directly on GitHub.

Standard library only.

Examples:
  python3 scripts/make_catalog.py --root /path/to/PHENOTYPE --out docs/phenotype_catalog.md
  python3 scripts/make_catalog.py --manifest UKB/metadata/MANIFEST.tsv CLSA/metadata/MANIFEST.tsv --out docs/phenotype_catalog.md

If a cell is blank or non-numeric it is ignored in the totals, so the catalog
works even when the manifest is only partially filled.
"""

import argparse
import csv
import glob
import os
from collections import defaultdict
from datetime import datetime


def find_manifests(root):
    hits = []
    for pat in ("metadata/MANIFEST.tsv", "*/metadata/MANIFEST.tsv", "*/*/metadata/MANIFEST.tsv"):
        hits.extend(glob.glob(os.path.join(root, pat)))
    return sorted(set(hits))


def read_rows(paths):
    rows = []
    for p in paths:
        with open(p, newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t"):
                rows.append({k: (v.strip() if isinstance(v, str) else v) for k, v in r.items()})
    return rows


def as_int(value):
    try:
        return int(str(value).strip())
    except (ValueError, TypeError):
        return None


def joined(values):
    vals = sorted({v for v in values if v})
    return ", ".join(vals) if vals else "-"


def build_catalog(rows, title):
    active = [r for r in rows if (r.get("status", "active") or "active").lower() != "deprecated"]
    by_cohort = defaultdict(lambda: defaultdict(list))
    for r in active:
        cohort = (r.get("cohort") or "unspecified").lower()
        trait = (r.get("trait") or "unspecified").lower()
        by_cohort[cohort][trait].append(r)

    out = []
    out.append("# Phenotype catalog")
    out.append("")
    out.append(title)
    out.append("")
    out.append("Generated on %s from %d active manifest rows. Do not edit by hand; "
               "regenerate with `scripts/make_catalog.py`." % (datetime.now().strftime("%Y-%m-%d"), len(active)))
    out.append("")

    total_traits = len({t for c in by_cohort.values() for t in c})
    out.append("Cohorts: %d. Distinct traits: %d. Files catalogued: %d."
               % (len(by_cohort), total_traits, len(active)))
    out.append("")

    for cohort in sorted(by_cohort):
        out.append("## %s" % cohort.upper())
        out.append("")
        out.append("| Trait | Definitions | Ancestries | Sex | Roles | Files | Cases | Controls |")
        out.append("|-------|-------------|------------|-----|-------|------:|------:|---------:|")
        for trait in sorted(by_cohort[cohort]):
            recs = by_cohort[cohort][trait]
            defs = joined(r.get("definition", "") for r in recs)
            anc = joined(r.get("ancestry", "") for r in recs)
            sex = joined(r.get("sex", "") for r in recs)
            roles = joined(r.get("role", "") for r in recs)
            cases = [as_int(r.get("n_cases")) for r in recs]
            ctrls = [as_int(r.get("n_controls")) for r in recs]
            cases_sum = sum(c for c in cases if c is not None)
            ctrls_sum = sum(c for c in ctrls if c is not None)
            cases_str = str(cases_sum) if any(c is not None for c in cases) else "-"
            ctrls_str = str(ctrls_sum) if any(c is not None for c in ctrls) else "-"
            out.append("| %s | %s | %s | %s | %s | %d | %s | %s |"
                       % (trait, defs, anc, sex, roles, len(recs), cases_str, ctrls_str))
        out.append("")

    # Mermaid taxonomy: cohort -> trait
    out.append("## Taxonomy")
    out.append("")
    out.append("```mermaid")
    out.append("flowchart LR")
    for cohort in sorted(by_cohort):
        cnode = cohort.upper()
        for trait in sorted(by_cohort[cohort]):
            safe = trait.replace("-", "_")
            out.append("  %s --> %s_%s[%s]" % (cnode, cnode, safe, trait))
    out.append("```")
    out.append("")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Generate a phenotype catalog from MANIFEST.tsv files.")
    ap.add_argument("--manifest", nargs="+", help="one or more MANIFEST.tsv paths")
    ap.add_argument("--root", help="search for */metadata/MANIFEST.tsv under this root")
    ap.add_argument("--out", default="docs/phenotype_catalog.md", help="output markdown path")
    ap.add_argument("--title", default="Phenotypes organised under the lab naming conventions.",
                    help="one-line subtitle for the catalog")
    args = ap.parse_args()

    paths = list(args.manifest or [])
    if args.root:
        paths.extend(find_manifests(args.root))
    paths = sorted(set(paths))
    if not paths:
        ap.error("no manifests found; pass --manifest or --root")

    rows = read_rows(paths)
    md = build_catalog(rows, args.title)
    os.makedirs(os.path.dirname(args.out) or ".", exist_ok=True)
    with open(args.out, "w") as fh:
        fh.write(md + "\n")
    print("Wrote %s from %d manifest file(s), %d rows." % (args.out, len(paths), len(rows)))


if __name__ == "__main__":
    main()

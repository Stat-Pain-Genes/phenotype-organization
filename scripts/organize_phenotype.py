#!/usr/bin/env python3
"""
organize_phenotype.py

Scan a PHENOTYPE working tree, parse each current filename into controlled
tokens, and propose a new name plus a target folder following the conventions
in CONVENTIONS.md. By default this writes a review plan (a TSV) and changes
nothing on disk. After you edit the plan, run again with --execute to copy
files into the new tree with a full journal and md5 verification.

Standard library only (runs on Narval with no pip install).

Typical use on Narval (single-line commands to avoid bracketed-paste issues):

  python3 organize_phenotype.py --root /lustre06/project/6070409/ekabongo/PHENOTYPE --out plan.tsv
  # review and edit plan.tsv (the 'action' column), then:
  python3 organize_phenotype.py --execute --plan plan.tsv --dest-root /lustre06/project/6070409/ekabongo/PHENOTYPE_v2

Naming grammar for analysis-ready files (only those are renamed):
  {cohort}_{trait}_{ancestry}[_{sex}][_{def}][_{related}]_{role}[_{tool}]_v{N}.{ext}
Files routed to raw/, derived/, code/, genotype/ and metadata/ keep their
original name and are only relocated, so internal script references do not break.
"""

import argparse
import csv
import hashlib
import os
import re
import shutil
import sys
from datetime import datetime

# ----------------------------------------------------------------------------
# Controlled vocabularies
# ----------------------------------------------------------------------------

CODE_EXT = {"r", "py", "sh", "pl", "ipynb"}
GENO_EXT = {"bed", "bim", "fam", "log", "genome", "bgen", "sample", "pgen", "psam", "pvar"}
DOC_EXT = {"pdf", "md"}
DICT_EXT = {"xlsm", "xlsx", "xls", "docx", "doc"}

ANALYSIS_ROLES = {"pheno", "covar", "phenocovar", "samples", "ids", "subsample", "prs"}

# trait detection. order matters: most specific first.
# each entry: (canonical_trait, list_of_lowercase_substrings_that_signal_it)
# asthma sub-types are handled separately because they need the word "asthma".


def detect_trait(low, tokens):
    # asthma family (needs the word asthma)
    if "asthma" in low:
        if "child" in low:
            return "asthma-child", "ok"
        if "young" in low:
            return "asthma-young", "ok"
        if "old" in low:
            return "asthma-old", "ok"
        return "asthma", "ok"

    # respiratory / other clinical
    if "copd" in low or ("fev1" in low and "fvc" in low):
        return "copd", "ok"
    if "derpession" in low:
        return "depression", "review-spelling-source"
    if "depression" in low:
        return "depression", "ok"
    if "mania" in low:
        return "mania-bmd", "review-ambiguous"

    # pain sites and headache
    if "widespread" in low:
        return "widespreadpain", "ok"
    if "mcp" in low:
        return "mcp", "ok"
    if "chronic_pain" in low or "chronicpain" in low or "chr_pain" in low or "chronic pain" in low:
        return "chronicpain", "ok"
    if "multisite" in low or "body_site" in low or "multi_site" in low:
        return "multisite", "review-multitrait"
    if "headache" in low or "head" in tokens:
        return "headache", "ok"
    if "neck" in low or "shoulder" in low:
        return "neck-shoulder", "ok"
    if "back" in low:
        return "backpain", "ok"
    if "knee" in low:
        return "kneepain", "ok"
    if "hip" in low:
        return "hippain", "ok"
    if "face" in low:
        return "facepain", "ok"
    if "stomach" in low or "abdmn" in low or "abdominal" in low:
        return "stomach-abdominal", "ok"
    if "migrane" in low or "migraine" in low:
        return "migraine", "ok"
    if "tmj" in low:
        return "tmj", "ok"
    if "jaw" in low:
        return "tmj", "review-jaw-to-tmj"

    return None, "no-trait"


def detect_ancestry(low, tokens):
    if "non_eur" in low or ("non" in tokens and "eur" in tokens):
        return "noneur", "review-noneuropean"
    if "eur" in tokens or "europeans" in low or "european" in low:
        return "eur", "ok"
    if "afr" in tokens or "african" in low:
        return "afr", "ok"
    if "sas" in tokens:
        return "sas", "ok"
    if "eas" in tokens:
        return "eas", "ok"
    if "amr" in tokens:
        return "amr", "ok"
    return "", "no-ancestry"


def detect_sex(tokens):
    if "f" in tokens:
        return "f"
    if "m" in tokens:
        return "m"
    return ""


def detect_definition(low, tokens):
    if "nada" in low:
        return "nada"
    if "loose" in low:
        return "loose"
    if "strict" in low:
        return "strict"
    if "90" in tokens:
        return "def90"
    return ""


def detect_related(low):
    if "unrel" in low or "unrelated" in low:
        return "unrel"
    return ""


def detect_tool(low):
    for tool in ("regenie", "saige", "prsice", "plink", "bgen"):
        if tool in low:
            return tool
    return ""


def detect_role(low, tokens):
    # priority order is important
    if "ready_to_gwas" in low or "ready" in tokens:
        return "pheno"
    if "covar" in low or low.startswith("cov_") or "covariate" in low:
        return "covar"
    if "prs" in tokens:
        return "prs"
    if ("random" in tokens and "sample" in tokens) or "random_sample" in low or "subsample" in low:
        return "subsample"
    if "sample" in tokens:
        return "samples"
    if "gwas" in tokens:
        return "pheno"
    if "ids" in tokens or "id" in tokens:
        return "ids"
    return ""


# markers that mean a file is intermediate or spans many traits -> derived/
DERIVED_MARKERS = (
    "merged", "pheno_cov", "pheno_covar", "qc_filter", "qc_filtering",
    "ethnicity", "illnesses", "full_pc", "covars_full", "sqc", "the_clean",
    "combined_pheno", "sex_mismatch", "mt_recode", "recode", "multisite",
    "body_site", "pca_new_dataset", "pheno_cov_pca", "filters", "vit",
    "group_", "drug_all", "medication", "medi_", "med_",
)

JUNK_EXACT = {"head", ".ds_store"}


def is_junk(name, low, path_parts):
    if "__macosx" in [p.lower() for p in path_parts]:
        return True, "macosx-artifact"
    if low in JUNK_EXACT:
        return True, "preview-or-system-file"
    if low.endswith("_head.txt") or low.endswith("_head") or low == "head.txt":
        return True, "head-preview"
    if "_test" in low:
        return True, "test-file"
    if low.endswith("~") or low.endswith(".tmp") or low.endswith(".swp"):
        return True, "temp-file"
    return False, ""


# ----------------------------------------------------------------------------
# Parsing one file
# ----------------------------------------------------------------------------


def split_ext(name):
    # treat compound plink names normally; just take the last dotted ext
    if "." in name:
        stem, ext = name.rsplit(".", 1)
        return stem, ext.lower()
    return name, ""


def tokenize(stem):
    return [t for t in re.split(r"[^A-Za-z0-9]+", stem.lower()) if t]


def detect_cohort(path_parts):
    upper = [p.upper() for p in path_parts]
    if "CLSA" in upper:
        return "clsa"
    if "UKB" in upper:
        return "ukb"
    return ""


def build_new_name(t):
    parts = [t["cohort"], t["trait"], t["ancestry"]]
    parts = [p for p in parts if p]
    for key in ("sex", "definition", "related", "role", "tool"):
        if t.get(key):
            parts.append(t[key])
    base = "_".join(parts)
    base = base + "_v" + str(t["version"])
    ext = t["ext"] if t["ext"] else "tsv"
    return base + "." + ext


def parse_file(full_path, root):
    rel = os.path.relpath(full_path, root)
    path_parts = rel.split(os.sep)
    name = path_parts[-1]
    low = name.lower()
    stem, ext = split_ext(name)
    tokens = tokenize(stem)
    cohort = detect_cohort(path_parts)

    t = {
        "old_path": full_path,
        "cohort": cohort,
        "trait": "",
        "ancestry": "",
        "sex": "",
        "definition": "",
        "related": "",
        "role": "",
        "tool": "",
        "version": 1,
        "ext": ext,
        "target_dir": "",
        "new_name": "",
        "new_relpath": "",
        "confidence": "",
        "action": "",
        "notes": "",
    }
    notes = []

    junk, why = is_junk(name, low, path_parts)
    if junk:
        t["target_dir"] = "QUARANTINE"
        t["new_name"] = name
        t["confidence"] = "review"
        t["action"] = "review"
        t["notes"] = why
        t["new_relpath"] = os.path.join("QUARANTINE", name)
        return t

    # code, docs, dictionaries, genotype, raw -> relocate only, keep name
    if ext in CODE_EXT:
        return finish_relocate(t, "code", name, "high", "script kept by name; check relative data paths")
    if ext in DOC_EXT and ext != "md":
        return finish_relocate(t, "metadata/docs", name, "high", "documentation")
    if "showcase" in low or "dictionar" in low or "all_variables" in low or "data_preview" in low:
        return finish_relocate(t, "metadata", name, "high", "data dictionary or guide")
    if "definition" in low:
        return finish_relocate(t, "metadata", name, "high", "phenotype definition; transcribe into phenotype_definitions.tsv")
    if ext in GENO_EXT:
        return finish_relocate(t, "genotype", name, "high", "genotype file")
    if "proteomics" in low or "ukb727007" in low:
        return finish_relocate(t, "raw", name, "high", "omics source table")
    if "w20802" in low or "withdraw" in low:
        return finish_relocate(t, "metadata", name, "high", "consent withdrawal list")
    if name.startswith("raw") or ext == "tab" or ext == "ssv":
        return finish_relocate(t, "raw", name, "high", "raw extract")
    if ext in DICT_EXT:
        return finish_relocate(t, "raw", name, "medium", "review: dictionary or source spreadsheet")

    # multi-trait or intermediate processing tables -> derived (keep name)
    if any(m in low for m in DERIVED_MARKERS):
        return finish_relocate(t, "derived", name, "medium", "intermediate or multi-trait table; kept by name")

    # otherwise try to parse as an analysis-ready, trait-specific file
    trait, trait_note = detect_trait(low, tokens)
    anc, anc_note = detect_ancestry(low, tokens)
    t["ancestry"] = anc
    t["sex"] = detect_sex(tokens)
    t["definition"] = detect_definition(low, tokens)
    t["related"] = detect_related(low)
    t["tool"] = detect_tool(low)
    t["role"] = detect_role(low, tokens)

    # routing and confidence
    if trait is None:
        # a trait-less list of ids or samples is still useful; keep it by name
        if t["role"] in ("samples", "ids", "subsample"):
            return finish_relocate(t, "derived", name, "medium", "trait-less id or sample list; kept by name")
        t["target_dir"] = "QUARANTINE"
        t["new_name"] = name
        t["new_relpath"] = os.path.join("QUARANTINE", name)
        t["confidence"] = "review"
        t["action"] = "review"
        notes.append("could-not-identify-trait")
        t["notes"] = ";".join(notes)
        return t

    t["trait"] = trait
    if trait_note != "ok":
        notes.append(trait_note)
    if anc_note != "ok":
        notes.append(anc_note)
    if "random" in tokens and "sample" in tokens and t["role"] == "prs":
        notes.append("prs-on-random-subsample")

    if not t["role"]:
        # trait known but role unclear: default to pheno but flag
        t["role"] = "pheno"
        notes.append("role-defaulted-to-pheno")

    t["target_dir"] = "analysis/" + trait
    t["new_name"] = build_new_name(t)
    cohort_prefix = (t["cohort"].upper() + os.sep) if t["cohort"] else ""
    t["new_relpath"] = cohort_prefix + t["target_dir"] + "/" + t["new_name"]

    # confidence: high if trait+role+ancestry all clean and no review notes
    review_flags = [n for n in notes if n.startswith("review") or "could-not" in n or "noneuropean" in n]
    if review_flags:
        t["confidence"] = "review"
        t["action"] = "review"
    elif not t["ancestry"] or "role-defaulted-to-pheno" in notes:
        t["confidence"] = "medium"
        t["action"] = "copy"
    else:
        t["confidence"] = "high"
        t["action"] = "copy"

    t["notes"] = ";".join(notes)
    return t


def finish_relocate(t, target_dir, name, confidence, note):
    t["target_dir"] = target_dir
    t["new_name"] = name
    cohort_prefix = (t["cohort"].upper() + os.sep) if t["cohort"] else ""
    t["new_relpath"] = cohort_prefix + target_dir + "/" + name
    t["confidence"] = confidence
    t["action"] = "copy" if confidence in ("high", "medium") else "review"
    t["notes"] = note
    return t


# ----------------------------------------------------------------------------
# Plan writing and execution
# ----------------------------------------------------------------------------

FIELDS = [
    "old_path", "cohort", "trait", "ancestry", "sex", "definition", "related",
    "role", "tool", "version", "ext", "target_dir", "new_name", "new_relpath",
    "confidence", "action", "notes",
]


def flag_collisions(rows):
    from collections import defaultdict
    seen = defaultdict(list)
    for r in rows:
        if r["action"] == "copy" and r["target_dir"] != "QUARANTINE":
            seen[r["new_relpath"]].append(r)
    for relpath, group in seen.items():
        if len(group) > 1:
            for r in group:
                r["confidence"] = "review"
                r["action"] = "review"
                extra = "name-collision(%d files share this target)" % len(group)
                r["notes"] = (r["notes"] + ";" + extra) if r["notes"] else extra
    return rows


def scan(root):
    rows = []
    for dirpath, dirnames, filenames in os.walk(root):
        # do not descend into a destination tree if it sits inside root
        dirnames[:] = [d for d in dirnames if not d.endswith("_organized") and not d.endswith("_v2")]
        for fn in filenames:
            full = os.path.join(dirpath, fn)
            if os.path.islink(full):
                continue
            rows.append(parse_file(full, root))
    rows = flag_collisions(rows)
    rows.sort(key=lambda r: (r["confidence"] != "review", r["new_relpath"]))
    return rows


def write_plan(rows, out_path):
    with open(out_path, "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=FIELDS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        for r in rows:
            w.writerow({k: r.get(k, "") for k in FIELDS})


def summarise(rows):
    from collections import Counter
    by_target = Counter(r["target_dir"].split("/")[0] for r in rows)
    by_conf = Counter(r["confidence"] for r in rows)
    print("Scanned files: %d" % len(rows))
    print("By target:")
    for k, v in sorted(by_target.items()):
        print("  %-14s %d" % (k, v))
    print("By confidence:")
    for k, v in sorted(by_conf.items()):
        print("  %-8s %d" % (k, v))
    review = [r for r in rows if r["confidence"] == "review"]
    if review:
        print("Needs review (%d):" % len(review))
        for r in review[:40]:
            print("  %-55s -> %-12s [%s]" % (os.path.basename(r["old_path"]), r["target_dir"], r["notes"]))
        if len(review) > 40:
            print("  ... and %d more (see the plan file)" % (len(review) - 40))


def md5sum(path, chunk=1 << 20):
    h = hashlib.md5()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(chunk), b""):
            h.update(block)
    return h.hexdigest()


def execute(plan_path, dest_root):
    ts = datetime.now().strftime("%Y%m%d_%H%M%S")
    os.makedirs(dest_root, exist_ok=True)
    log_path = os.path.join(dest_root, "_MIGRATION_LOG_%s.tsv" % ts)
    quarantine = os.path.join(dest_root, "_QUARANTINE")
    counts = {"copied": 0, "skipped": 0, "exists": 0, "quarantined": 0, "missing": 0, "review": 0, "mismatch": 0}

    with open(plan_path, newline="") as fh, open(log_path, "w", newline="") as lf:
        reader = csv.DictReader(fh, delimiter="\t")
        logger = csv.writer(lf, delimiter="\t", lineterminator="\n")
        logger.writerow(["timestamp", "action", "old_path", "new_path", "md5", "status"])

        for row in reader:
            action = (row.get("action") or "").strip().lower()
            src = row["old_path"]
            stamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            if action in ("skip", ""):
                counts["skipped"] += 1
                logger.writerow([stamp, action or "skip", src, "", "", "skipped"])
                continue
            if action == "review":
                counts["review"] += 1
                logger.writerow([stamp, "review", src, "", "", "left-for-review"])
                continue
            if not os.path.exists(src):
                counts["missing"] += 1
                logger.writerow([stamp, action, src, "", "", "source-missing"])
                continue

            if action == "delete":
                dst = os.path.join(quarantine, os.path.basename(src))
                os.makedirs(quarantine, exist_ok=True)
                if os.path.exists(dst):
                    counts["exists"] += 1
                    logger.writerow([stamp, "delete", src, dst, "", "quarantine-target-exists"])
                    continue
                shutil.copy2(src, dst)
                counts["quarantined"] += 1
                logger.writerow([stamp, "delete", src, dst, "", "moved-to-quarantine"])
                continue

            # action == copy (or move treated as copy for safety)
            dst = os.path.join(dest_root, row["new_relpath"].replace("/", os.sep))
            if os.path.exists(dst):
                counts["exists"] += 1
                logger.writerow([stamp, "copy", src, dst, "", "target-exists-skipped"])
                continue
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            before = md5sum(src)
            shutil.copy2(src, dst)
            after = md5sum(dst)
            if before == after:
                counts["copied"] += 1
                logger.writerow([stamp, "copy", src, dst, after, "ok"])
            else:
                counts["mismatch"] += 1
                logger.writerow([stamp, "copy", src, dst, after, "MD5-MISMATCH"])

    print("Execution complete. Journal: %s" % log_path)
    for k in ("copied", "quarantined", "exists", "skipped", "review", "missing", "mismatch"):
        print("  %-12s %d" % (k, counts[k]))
    if counts["mismatch"]:
        print("WARNING: md5 mismatches detected. Inspect the journal before deleting any source.")


# ----------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------


def main():
    ap = argparse.ArgumentParser(description="Plan and execute a phenotype file reorganisation.")
    ap.add_argument("--root", help="root of the existing PHENOTYPE tree to scan")
    ap.add_argument("--out", default="rename_plan.tsv", help="output plan path (planning mode)")
    ap.add_argument("--execute", action="store_true", help="execute an edited plan (copies files)")
    ap.add_argument("--plan", help="plan TSV to execute")
    ap.add_argument("--dest-root", help="destination root for the new tree (execute mode)")
    args = ap.parse_args()

    if args.execute:
        if not args.plan or not args.dest_root:
            ap.error("--execute requires --plan and --dest-root")
        execute(args.plan, args.dest_root)
        return

    if not args.root:
        ap.error("planning mode requires --root")
    if not os.path.isdir(args.root):
        ap.error("root not found: %s" % args.root)
    rows = scan(args.root)
    write_plan(rows, args.out)
    summarise(rows)
    print("\nPlan written to %s" % args.out)
    print("Review it, set the 'action' column (copy / skip / delete / review), then run with --execute.")


if __name__ == "__main__":
    main()

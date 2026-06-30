# Migration runbook (cluster)

Single-line commands, safe order, nothing destructive until you have reviewed
the plan. Set ROOT once and reuse it.

First, clone this repository on the cluster and run the commands from inside it,
so the script and template paths below resolve:

```
git clone git@github.com:<owner>/phenotype-organization.git && cd phenotype-organization
```

Set the working root (the existing data tree, not the repository):

```
ROOT=/home/ekabongo/projects/rrg-audginny/projects/PHENOTYPE
```

## Step 1. Back up and inventory (no changes)

Full tar backup, dated:

```
tar czf ~/PHENOTYPE_backup_$(date +%F).tar.gz -C $(dirname "$ROOT") "$(basename "$ROOT")"
```

Inventory with sizes:

```
find "$ROOT" -type f -printf '%p\t%s\n' > ~/PHENOTYPE_inventory_$(date +%F).tsv
```

Checksums of everything (lets you find exact-duplicate content later):

```
find "$ROOT" -type f -exec md5sum {} + > ~/PHENOTYPE_CHECKSUMS_$(date +%F).txt
```

List content duplicates (same bytes, different names):

```
awk '{print $1}' ~/PHENOTYPE_CHECKSUMS_*.txt | sort | uniq -d
```

## Step 2. Build the rename plan (no changes)

```
python3 scripts/organize_phenotype.py --root "$ROOT" --out ~/rename_plan.tsv
```

The script prints a summary and writes `~/rename_plan.tsv`. Nothing on disk
changed. Open the plan in a spreadsheet or with column:

```
column -t -s $'\t' ~/rename_plan.tsv | less -S
```

## Step 3. Review the plan

For every row, the `action` column is one of:

- `copy`   accept the proposed `new_relpath`
- `skip`   leave the file where it is, do not migrate
- `delete` move the file to `_QUARANTINE` in the destination (never removed)
- `review` the script was unsure; decide, then change to one of the above

Things to resolve before executing:

- Rows flagged `name-collision`: two source files map to the same target. Bump
  one to `_v2`, or add a discriminating token, by editing `new_name` and
  `new_relpath` in the plan.
- Rows with `no-ancestry`: if you know the cohort is European, add `eur` into
  `ancestry`, `new_name` and `new_relpath` (or accept the ancestry-less name).
- Rows in QUARANTINE: confirm they are truly disposable (`head`, `*_head.txt`,
  `*_test.tab`, `__MACOSX`) and set them to `delete`, or rescue them.
- `mania-bmd` and any `review-ambiguous`: confirm the real trait.

You only ever hand-edit the plan TSV. The script does the rest.

## Step 4. Execute into a new tree (copies, with journal and md5)

```
python3 scripts/organize_phenotype.py --execute --plan ~/rename_plan.tsv --dest-root "${ROOT}_v2"
```

This copies (never moves) every `copy` row into `${ROOT}_v2`, verifies md5 before
and after, quarantines `delete` rows, and writes a journal
`${ROOT}_v2/_MIGRATION_LOG_<timestamp>.tsv`. Sources are untouched.

Check the journal for any problem:

```
awk -F'\t' '$6!="ok" && NR>1 {print}' "${ROOT}_v2"/_MIGRATION_LOG_*.tsv
```

A clean run shows no `MD5-MISMATCH` and no `source-missing`.

## Step 5. Validate, then seed the registers

Spot-check counts match for a few files (old versus new):

```
wc -l "$ROOT"/UKB/UKB_pheno/back_90_GWAS_regenie.txt "${ROOT}_v2"/UKB/analysis/backpain/ukb_backpain_def90_pheno_regenie_v1.txt
```

Copy the templates into the new tree and start filling them:

```
cp CONVENTIONS.md "${ROOT}_v2"/ ; cp templates/MANIFEST_template.tsv "${ROOT}_v2"/UKB/metadata/MANIFEST.tsv ; cp templates/MANIFEST_template.tsv "${ROOT}_v2"/CLSA/metadata/MANIFEST.tsv
```

```
cp templates/phenotype_definitions_template.tsv "${ROOT}_v2"/UKB/metadata/phenotype_definitions.tsv ; cp templates/phenotype_definitions_template.tsv "${ROOT}_v2"/CLSA/metadata/phenotype_definitions.tsv
```

Once you have filled in the manifests (one row per file, with counts and source
script), regenerate the phenotype catalog with counts:

```
python3 scripts/make_catalog.py --root "${ROOT}_v2" --out docs/phenotype_catalog.md
```

Commit the refreshed catalog to the repository so colleagues see the current
organisation. The manifests themselves stay on the cluster and are not committed.

## Step 6. Cut over only when satisfied

Keep `${ROOT}` and the tar backup until you have used `${ROOT}_v2` for real work
and trust it. When ready, rename the old tree rather than deleting it:

```
mv "$ROOT" "${ROOT}_legacy_$(date +%F)" && mv "${ROOT}_v2" "$ROOT"
```

Initialise git for the code folder so future outputs are traceable:

```
cd "$ROOT"/code && git init && git add -A && git commit -m "Initial import of phenotype scripts"
```

Notes:
- The script uses the standard library only, so no module load or pip is needed.
- It only renames analysis-ready files. Everything in raw, derived, code,
  genotype and metadata keeps its name and is only relocated, so script paths
  stay valid. Update any hard-coded data paths inside scripts after cutover.

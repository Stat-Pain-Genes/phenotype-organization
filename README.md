# Phenotype organization and naming toolkit

Conventions, tooling and a catalog for organising GWAS phenotype files across
cohorts (CLSA and UK Biobank) for the chronic pain and asthma work. The goal is
simple: one naming grammar, one folder layout, and one manifest that links every
analysis-ready file back to the script, the commit and the raw source that
produced it, so the work is searchable and reproducible.

No participant data lives in this repository. It contains only code, conventions
and templates. UK Biobank and CLSA data stay on the secure compute environment
and must never be committed here. See the safety note below.

## Why this exists

The data was never the problem; the absence of a shared grammar was. The same
phenotype had many spellings (`back`, `back_90`, `back_Eur`, `back_F`,
`back_pain`, `Back_loose_ready_to_GWAS`), inconsistent casing (`EUR` vs `Eur`),
frozen typos (`Migrane`, `abdmn`), and ambiguous suffixes (`_sample` meaning
either an ID list or a random subsample). Nothing linked a file to the script
and definition behind it. This repository fixes that with four rules: separate
code from data, separate lifecycle stages, keep analysis-ready files immutable
and versioned, and impose a single naming grammar backed by a manifest.

## Naming grammar

Analysis-ready files follow one positional grammar (full reference in
[CONVENTIONS.md](CONVENTIONS.md)):

```
{cohort}_{trait}_{ancestry}[_{sex}][_{def}][_{related}]_{role}[_{tool}]_v{N}.{ext}
```

Examples:

```
back_90_GWAS_regenie.txt          -> ukb_backpain_def90_pheno_regenie_v1.txt
Cov_back_EUR_Unrel_loose_Def.txt  -> clsa_backpain_eur_loose_unrel_covar_v1.txt
back_random_sample.txt            -> ukb_backpain_subsample_v1.txt
Migrane_strict_ready_to_GWAS      -> clsa_migraine_strict_pheno_v1.tsv
younger_adults_asthma_90_GWAS.txt -> ukb_asthma-young_def90_pheno_v1.txt
```

Files in `raw/`, `derived/`, `code/`, `genotype/` and `metadata/` keep their
original name and are only relocated, so script paths do not break.

## Directory layout (per cohort)

```
PHENOTYPE/
  code/            git repo: all scripts and shared functions
  CLSA/
    genotype/      plink and bgen
    raw/           provided extracts, .tab, dictionaries source
    derived/       cleaned or merged intermediate tables (multi-trait)
    analysis/      analysis-ready, one folder per trait
      backpain/  kneepain/  migraine/  asthma/  ...
    metadata/      MANIFEST.tsv, phenotype_definitions.tsv, README, CHECKSUMS
      docs/        guides and showcase PDFs
  UKB/             identical structure
```

## Phenotype catalog

The full list of phenotypes and how they are organised is in
[docs/phenotype_catalog.md](docs/phenotype_catalog.md). The high-level taxonomy:

```mermaid
flowchart LR
  PAIN[Chronic pain] --> back[backpain]
  PAIN --> neck[neck-shoulder]
  PAIN --> knee[kneepain]
  PAIN --> hip[hippain]
  PAIN --> head[headache]
  PAIN --> face[facepain]
  PAIN --> stom[stomach-abdominal]
  PAIN --> mig[migraine]
  PAIN --> tmj[tmj]
  COMP[Composite pain] --> mcp[mcp]
  COMP --> wide[widespreadpain]
  COMP --> chronic[chronicpain]
  RESP[Respiratory] --> asthma[asthma]
  asthma --> ac[asthma-child]
  asthma --> ay[asthma-young]
  asthma --> ao[asthma-old]
  RESP --> copd[copd]
```

Each trait is studied in CLSA, UK Biobank, or both, under one or more case
definitions (`loose`, `strict`, `def90`, `nada`). Once the manifest is filled,
regenerate the catalog with counts per cohort using:

```
python3 scripts/make_catalog.py --root /path/to/PHENOTYPE --out docs/phenotype_catalog.md
```

See [examples/phenotype_catalog.generated.example.md](examples/phenotype_catalog.generated.example.md)
for what the generated catalog looks like.

## Quick start

The migration is plan first, review, then execute. Nothing is destructive until
you have reviewed the plan, and the executor copies rather than moves, so the
originals are untouched. Full procedure in [RUNBOOK.md](RUNBOOK.md).

```
# 1. Build a rename plan (reads only, writes a TSV, changes nothing)
python3 scripts/organize_phenotype.py --root /path/to/PHENOTYPE --out rename_plan.tsv

# 2. Review rename_plan.tsv and set the 'action' column (copy / skip / delete / review)

# 3. Execute into a new tree, with a journal and md5 verification
python3 scripts/organize_phenotype.py --execute --plan rename_plan.tsv --dest-root /path/to/PHENOTYPE_v2
```

## What the toolkit guarantees

- Plan mode changes nothing on disk; it only proposes.
- Execute mode copies, never moves, and verifies md5 before and after each copy.
- Junk files (`head`, `*_head.txt`, `*_test.tab`, `__MACOSX`) are quarantined,
  never deleted; the `delete` action moves a file to `_QUARANTINE`.
- Name collisions (two source files mapping to the same target) are detected and
  held for review so you can resolve them.
- Definition files are routed to `metadata/`, not treated as phenotype data.
- Only analysis-ready files are renamed; everything else is relocated by name.

## Repository layout

```
.
  README.md
  LICENSE
  CONVENTIONS.md                          naming grammar and controlled vocabularies
  RUNBOOK.md                              step by step migration on the cluster
  CONTRIBUTING.md                         how to add a trait or vocabulary term
  scripts/
    organize_phenotype.py                 the scanner and executor
    make_catalog.py                       build the catalog from MANIFEST.tsv
  templates/
    MANIFEST_template.tsv                 the audit trail, one row per file
    phenotype_definitions_template.tsv    central case definitions
    README_template.md                    per cohort and per trait
  docs/
    phenotype_catalog.md                  the phenotype catalog
  examples/
    rename_plan.example.tsv               an example planner output
    MANIFEST.example.tsv                  an example filled manifest
    phenotype_catalog.generated.example.md an example generated catalog
```

## Publishing this repository

```
git init
git add -A
git commit -m "Phenotype organization toolkit, conventions and catalog"
git branch -M main
git remote add origin git@github.com:<owner>/phenotype-organization.git
git push -u origin main
```

Replace `<owner>` with the GitHub account or organisation. If the repository is
private and you use the GitHub CLI, `gh repo create <owner>/phenotype-organization --private --source=. --remote=origin --push` does the create and push in one step.

## Safety note on data

This repository must contain no participant-level data. The `.gitignore` blocks
common data extensions and the cohort folders, but you are the final check. UK
Biobank data in particular must never be placed in a public or shared
repository. Keep all data on the approved compute environment; commit only code,
conventions, templates and the catalog.

## License

Released under the MIT License. See [LICENSE](LICENSE).

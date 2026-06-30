# PHENOTYPE conventions

Single source of truth for how phenotype files are organised, named and tracked.
The helper script `organize_phenotype.py` implements these rules. If you change
a rule here, change it there too.

## Four principles

1. Separate code from data. All scripts live in `code/` under git. No `.R` or
   `.py` file sits next to data.
2. Separate lifecycle stages. A file is either raw input, an intermediate
   derived table, an analysis-ready product, or a result. Each has its own
   folder.
3. Analysis-ready files are immutable and versioned. You never overwrite a file
   that may have fed an analysis. You write `_v2`, and you record why in the
   manifest.
4. One grammar, one manifest. Every analysis-ready file follows the naming
   grammar below, and every file has a row in `MANIFEST.tsv`, which is the
   audit trail.

## Directory structure (per cohort)

```
PHENOTYPE/
  code/                     git repo: all scripts, shared functions
  CLSA/
    genotype/               plink and bgen files
    raw/                     provided extracts, .tab, dictionaries source
    derived/                 cleaned or merged intermediate tables (multi-trait)
    analysis/                analysis-ready, one folder per trait
      backpain/
      kneepain/
      migraine/
      asthma/
      ...
    metadata/                MANIFEST.tsv, phenotype_definitions.tsv, README, CHECKSUMS
      docs/                  guides, showcase PDFs
  UKB/                       identical structure
```

Rule of thumb for where a file goes:

- raw provided data, `.tab`, `.ssv`, dictionaries, proteomics source -> `raw/`
- cleaned, merged or multi-trait intermediate tables -> `derived/`
- one trait, ready to feed GWAS or PRS -> `analysis/{trait}/`
- definitions, dictionaries, guides, withdrawal lists -> `metadata/`
- scripts -> `code/`
- genotype -> `genotype/`

## Naming grammar (analysis-ready files only)

```
{cohort}_{trait}_{ancestry}[_{sex}][_{def}][_{related}]_{role}[_{tool}]_v{N}.{ext}
```

Fields are separated by underscores. A field never contains an underscore:
compound values use a hyphen (`neck-shoulder`, `stomach-abdominal`,
`asthma-young`). Everything is lower case. Bracketed fields appear only when
they discriminate.

Files in `raw/`, `derived/`, `code/`, `genotype/` and `metadata/` keep their
original name and are only relocated, so script references do not break.

### Controlled vocabularies

cohort: `clsa`, `ukb`

trait (pain and asthma core): `backpain`, `neck-shoulder`, `kneepain`,
`hippain`, `headache`, `facepain`, `stomach-abdominal`, `migraine`, `tmj`,
`mcp`, `widespreadpain`, `chronicpain`, `multisite`, `asthma`, `asthma-child`,
`asthma-young`, `asthma-old`. Other clinical traits in the tree:
`copd`, `depression`, `mania-bmd` (the last is ambiguous, confirm meaning).

ancestry: `eur`, `afr`, `sas`, `eas`, `amr`, `all`. Use `noneur` only as a
temporary review tag for legacy non-European lists.

sex: `f`, `m`. Omit when the file is mixed-sex.

def (case definition): `loose`, `strict`, `def90` (the 90 percent definition),
`nada` (the MCP definition you label Nada). Omit when there is a single
definition.

related: `unrel` when unrelated individuals were selected. Omit otherwise.

role: `pheno` (phenotype table), `covar` (covariates), `phenocovar` (merged),
`samples` (a list of sample IDs to keep), `ids` (an ID list), `subsample` (a
random subsample), `prs` (a polygenic score output).

tool (optional): `regenie`, `saige`, `plink`, `prsice`, `bgen`. Add only when
the file format is tool specific.

ext: `tsv` for tables by default, otherwise the real extension (`txt`, `csv`,
`bed`, `bim`, `fam`).

### Worked examples (real files to new names)

```
back_90_GWAS_regenie.txt          -> ukb_backpain_def90_pheno_regenie_v1.txt
cov_back_90_GWAS_regenie.txt      -> ukb_backpain_def90_covar_regenie_v1.txt
back_Eur_prs.txt                  -> ukb_backpain_eur_prs_v1.txt
back_F.txt                        -> ukb_backpain_eur_f_pheno_v1.txt   (set ancestry after review)
back_sample.txt                   -> ukb_backpain_samples_v1.txt
back_random_sample.txt            -> ukb_backpain_subsample_v1.txt
Cov_back_EUR_Unrel_loose_Def.txt  -> clsa_backpain_eur_loose_unrel_covar_v1.txt
Migrane_strict_ready_to_GWAS      -> clsa_migraine_strict_pheno_v1.tsv
knee_GWAS_saige.txt               -> clsa_kneepain_pheno_saige_v1.txt
younger_adults_asthma_90_GWAS.txt -> ukb_asthma-young_def90_pheno_v1.txt
stomach_abdmn_Eur.txt             -> ukb_stomach-abdominal_eur_pheno_v1.txt
```

This fixes the legacy problems in one pass: the `Migrane` and `abdmn`
misspellings, the `EUR` versus `Eur` casing, and the ambiguity of `_sample`
(now `samples` for an ID list, `subsample` for a random draw).

## Traceability

Three registers live in each cohort `metadata/` folder.

### MANIFEST.tsv

One row per file. This is the audit trail and it replaces any manual search.
Columns: `file, cohort, trait, ancestry, sex, definition, related, role, tool,
version, ext, n_total, n_cases, n_controls, source_script, source_commit,
source_raw, date_created, md5, status, notes`.

`source_script` plus `source_commit` (the short git hash) link a file to the
exact script that produced it. `source_raw` names the upstream field or `.tab`.
`md5` lets you prove a file is unchanged at submission time. `status` is
`active` or `deprecated`.

### phenotype_definitions.tsv

Central definitions, so the `def` token in a filename points to a precise rule.
Columns: `trait, definition, cohort, fields_used, codes, threshold,
description`. This replaces the scattered `*_definition_*.txt` files.

### README.md

A short note per cohort and per trait folder: what is here, who produced it and
when. A template is provided.

## Workflow that keeps the boundary closed

Every generating script: (1) lives in `code/` under git; (2) carries a header
documenting inputs, outputs and the definition used; (3) writes its output into
`analysis/{trait}/` with the conventional name; (4) appends a row to
`MANIFEST.tsv` with `git rev-parse --short HEAD` and the `md5sum`. From any file
you can then walk back to the commit and the raw source.

## Versioning rule

Analysis-ready files are immutable. To change a phenotype, write `_v2`, set the
old row `status = deprecated` in the manifest, and add the new row. Never edit a
file in place once it may have fed an analysis.

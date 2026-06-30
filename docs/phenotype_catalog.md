# Phenotype catalog

The phenotypes studied across CLSA and UK Biobank, organised under the naming
conventions in [../CONVENTIONS.md](../CONVENTIONS.md). This page is the
conceptual catalog: which traits exist, in which cohorts, and under which case
definitions. The counts per cohort are produced separately by
`scripts/make_catalog.py` from the filled `MANIFEST.tsv`, so they stay current.
See [../examples/phenotype_catalog.generated.example.md](../examples/phenotype_catalog.generated.example.md)
for the generated form.

Case definitions used across the programme:

- `loose`: broad, self-reported inclusion.
- `strict`: restricted, typically requiring chronicity (pain for three months or
  more).
- `def90`: the 90 percent certainty definition.
- `nada`: the multisite chronic pain definition labelled Nada.

The exact fields, codes and thresholds for each definition live in
`metadata/phenotype_definitions.tsv`.

## Chronic pain by body site

| Trait | Cohorts | Definitions | Notes |
|-------|---------|-------------|-------|
| backpain | CLSA, UKB | loose, strict, def90 | sex-split versions exist in UKB |
| neck-shoulder | UKB | def90 | UK Biobank pain site "neck or shoulder" |
| kneepain | CLSA, UKB | loose, strict, def90 | |
| hippain | UKB | def90 | sex-split versions exist |
| headache | UKB | def90 | distinct from migraine |
| facepain | UKB | def90 | |
| stomach-abdominal | UKB | def90 | |
| migraine | CLSA, UKB | loose, strict | |
| tmj | CLSA, UKB | by ancestry | temporomandibular joint, includes jaw pain |

## Composite pain phenotypes

| Trait | Cohorts | Definitions | Notes |
|-------|---------|-------------|-------|
| mcp | UKB | nada, def90 | multisite chronic pain |
| widespreadpain | UKB | def90 | pain all over the body |
| chronicpain | CLSA, UKB | loose, strict | overall chronic pain status |
| multisite | CLSA | by count of sites | number of painful body sites |

## Respiratory

| Trait | Cohorts | Definitions | Notes |
|-------|---------|-------------|-------|
| asthma | CLSA, UKB | loose, strict, def90 | includes an asthma per se definition in UKB |
| asthma-child | CLSA, UKB | loose, strict | childhood onset |
| asthma-young | CLSA, UKB | loose, strict | younger adult onset |
| asthma-old | CLSA, UKB | loose, strict | older adult onset |
| copd | UKB | spirometry based | derived from FEV1 and FVC |

## Other clinical traits in the tree

| Trait | Cohorts | Definitions | Notes |
|-------|---------|-------------|-------|
| depression | UKB | age categorised | confirm exact derivation |
| mania-bmd | UKB | age categorised | ambiguous label; confirm whether bipolar mood disorder or bone mineral density |

## Ancestries and roles

Ancestry strata in use: `eur` (primary), with `afr` and other strata where
sample size allows. Per trait, the analysis folder typically holds a phenotype
table (`pheno`), covariates (`covar`), a sample or ID list (`samples`, `ids`), a
random subsample for sensitivity work (`subsample`), and polygenic score outputs
(`prs`), each named per the grammar and recorded in the manifest.

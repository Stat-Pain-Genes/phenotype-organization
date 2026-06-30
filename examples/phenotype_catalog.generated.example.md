# Phenotype catalog

Example catalog generated from examples/MANIFEST.example.tsv (illustrative numbers, not real).

Generated on 2026-06-30 from 10 active manifest rows. Do not edit by hand; regenerate with `scripts/make_catalog.py`.

Cohorts: 2. Distinct traits: 4. Files catalogued: 10.

## CLSA

| Trait | Definitions | Ancestries | Sex | Roles | Files | Cases | Controls |
|-------|-------------|------------|-----|-------|------:|------:|---------:|
| backpain | loose | eur | - | covar, pheno | 2 | 9000 | 21000 |
| kneepain | loose | eur | - | pheno | 1 | 7100 | 22900 |
| migraine | strict | eur | - | pheno | 1 | 4000 | 26000 |

## UKB

| Trait | Definitions | Ancestries | Sex | Roles | Files | Cases | Controls |
|-------|-------------|------------|-----|-------|------:|------:|---------:|
| asthma-young | def90 | eur | - | pheno | 1 | 30000 | 370000 |
| backpain | def90 | eur | - | covar, pheno, prs | 3 | 120000 | 280000 |
| kneepain | def90 | eur | - | pheno | 1 | 90000 | 310000 |
| migraine | - | eur | - | pheno | 1 | 25000 | 375000 |

## Taxonomy

```mermaid
flowchart LR
  CLSA --> CLSA_backpain[backpain]
  CLSA --> CLSA_kneepain[kneepain]
  CLSA --> CLSA_migraine[migraine]
  UKB --> UKB_asthma_young[asthma-young]
  UKB --> UKB_backpain[backpain]
  UKB --> UKB_kneepain[kneepain]
  UKB --> UKB_migraine[migraine]
```


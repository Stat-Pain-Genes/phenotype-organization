# {COHORT} / {trait}

What is in this folder and how it was produced.

- Trait: {trait}
- Cohort: {COHORT}
- Definitions used: see metadata/phenotype_definitions.tsv (rows for {trait})
- Produced by: {script path in code/}
- Produced on: {date}

## Files

| file | role | definition | ancestry | n_cases | notes |
|------|------|------------|----------|---------|-------|
| ukb_{trait}_..._pheno_v1.txt | pheno | def90 | eur | | |
| ukb_{trait}_..._covar_v1.txt | covar | | eur | | |

## How to regenerate

```
# one-line command that reproduces these files, for example:
Rscript code/{COHORT}_script/{script}.R
```

Every file here is also recorded in metadata/MANIFEST.tsv with its source script,
git commit and md5. Do not edit files in place; write _v2 and update the manifest.

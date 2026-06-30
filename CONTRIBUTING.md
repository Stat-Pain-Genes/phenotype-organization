# Contributing

This repository is the shared reference for how the lab organises phenotype
files. Keep changes small and consistent, and never commit data.

## Adding a new trait

1. Choose a canonical token: lower case, no underscores inside the token, use a
   hyphen for compounds (for example `neck-shoulder`).
2. Add it to the trait vocabulary in [CONVENTIONS.md](CONVENTIONS.md) and to
   [docs/phenotype_catalog.md](docs/phenotype_catalog.md).
3. Add detection for it in `scripts/organize_phenotype.py`, in `detect_trait`.
   Place more specific patterns before more general ones.
4. If it needs a new case definition, add a row to
   `templates/phenotype_definitions_template.tsv` and document the fields.

## Adding a vocabulary term (ancestry, role, definition, tool)

Add it in `CONVENTIONS.md` and in the matching detector in
`scripts/organize_phenotype.py` (`detect_ancestry`, `detect_role`,
`detect_definition`, `detect_tool`). Keep the controlled set closed; do not allow
free text.

## Testing a change

Build a small mock tree of representative filenames and run the planner against
it, then confirm the proposed names and that nothing unexpected lands in
QUARANTINE:

```
python3 scripts/organize_phenotype.py --root /path/to/mock --out /tmp/plan.tsv
```

The script is standard library only. Keep it that way so it runs anywhere
without installation.

## Style

No em dashes or en dashes in documents or code comments; use commas, colons,
parentheses, or hyphens for ranges. Prefer dense, direct prose. All code and
documentation in English.

# Team declaration (per the ABL2 document)

Team of four, permitted by the faculty (keep the permission message with the
submission). Roles declared on the report front page and here:

| Role | Teammate | Ownership |
| --- | --- | --- |
| A | Literature, analysis & docs lead | `l1i_nextline` module + walkthrough · `storage_budget.py` · `bootstrap.py`, `parse_stats.py`, `make_figures.py` (dummy CSV in `tests/`) · literature table, DOI verification, gap statement · README / report assembly / CO-PO-PSO |
| B | Build, traces & baseline lead — **Tejesh C** | vcpkg build + pinned commit (`docs/env.md`, `docs/build_recipe.md`, `scripts/build.sh`) · manifest, seeded draw, download, `selected.csv`, prereg · `run_all.py` / `run_all.sh`, `gen_variants.py`, config-diff checker, determinism + cross-machine check, baseline report & plot |
| C | Entangling-style (EIP) lead | `l1i_eip` module + variants + walkthrough · sanity check · EIP tuning grid and held-out runs |
| D | FDIP-style lead | `l1i_fdip` module + variants + walkthrough · `frontend_notes.md` · sanity check · FDIP tuning grid and held-out runs |

Rules honoured: individual items (handwritten notes, learning log, own report
text, viva readiness) stay with each student; commits are made under each
person's own account; nobody commits another person's work under their name
(see `CONTRIBUTIONS.md`).

Who runs what (machine time): survey of 40 baseline runs split three ways
across B, C and D; each implementer runs their own tuning grid on the 10
training traces; after the freeze commit each implementer runs their frozen
prefetcher on the 10 held-out traces (A's next-line run by B or D). B owns the
cross-machine determinism check before any results are mixed.

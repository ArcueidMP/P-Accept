# Architecture Autoresearch Scaffold

Experimental scaffold for iterative research-and-manuscript refinement targeting **computer architecture** (`ISCA`, `MICRO`, `HPCA`, `ASPLOS`) and **hardware/EDA** (`DAC`, `ICCAD`, `DATE`, `ASP-DAC`) venues, anchored by P-Accept's blind peer-comparison protocol.

## Design Invariants

- **Read-only venue priors**: Reads historical acceptance rates ($\pi_v$) and committee noise parameters directly from [`configs/venues.yaml`](../../configs/venues.yaml) without modifying shipped calibration weights or core protocol modules.
- **Zero-leak blinding & offline isolation**: Future runner adapters must invoke P-Accept's blind cohort and offline evaluator interfaces without exposing draft-revision metadata or enabling web search/browsing inside evaluator calls.
- **Copyright & repository hygiene**: Never commit copyrighted PDFs, `data/raw/`, `data/processed/`, or `results/raw_evals/`. Session artifacts remain lightweight JSON metadata only.

## Current Components

- [`schema.py`](schema.py):
  - `ArchVenueSpec` and `load_arch_venues()` for loading `computer_architecture` and `eda_hardware` venue priors from `configs/venues.yaml`.
  - `IterationRecord` and `AutoresearchSession` for structured tracking and JSON serialization of hypothesis/revision/evaluation cycles.
  - `compute_iteration_delta()` and `should_stop_loop()` for deterministic stopping checks (`target_p_accept_reached`, `max_iterations_reached`, `patience_exhausted`).
- [`tests/test_arch_autoresearch.py`](../../tests/test_arch_autoresearch.py): Offline deterministic unit tests covering venue loading, session persistence, validation, and loop stopping criteria.

## Planned Next Phases

1. **Blind evaluation runner integration**: Connect `AutoresearchSession` to P-Accept's Stage-1 / Stage-2 blind ranking pipeline using isolated peer cohorts and SHA-256 cached dossiers.
2. **Architecture-specific aspect diagnostics**: Map weakest-aspect signals (workload coverage, cycle-accurate simulator validity, RTL/area/power/thermal methodology, baseline fairness) into structured hypothesis templates.
3. **Controlled validation runs**: Benchmark whether hypothesis-driven revision loops improve held-out blind standing without overfitting to peer-cohort quirks.

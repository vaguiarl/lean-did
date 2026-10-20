# Example declarations

Run from the repository root, or replace `.agents/skills/lean-did` with the installed skill directory. Python 3.10+, Lean's elan shim, and the pinned Lean toolchain are required.

```bash
python3 .agents/skills/lean-did/scripts/verify_design.py \
  .agents/skills/lean-did/examples/staggered-supported.json \
  --output-dir artifacts/supported
```

This synthetic example has 8 cohorts, 33 requested target cells, 264 target-control candidates (including self candidates), and 98 eligible links. It exits 0 if Lean checks the generated declarations. Missing baselines, late-entry cohorts, future adopters, and one-period anticipation affect the exact control lists. It does not simulate or estimate outcomes.

```bash
python3 .agents/skills/lean-did/scripts/verify_design.py \
  .agents/skills/lean-did/examples/staggered.json \
  --output-dir artifacts/full-pilot
```

The original synthetic pilot requests 36 cells and 288 candidates, retaining the same 98 eligible links. Three requested periods (2027–2029 for the 2024 cohort) exceed its declared observations, which end in 2026. These are proved invalid targets, so the expected exit is **1**, `kernel_checked: true`, and `structural_status: "failed"`. They must not disappear from a report of what was requested.

`examples/card-krueger.json` projects Card–Krueger (1994) onto coarse ordered survey/intervention dates. It passes only conditional declared timing with anticipation set to zero. The extraction, substantive anticipation assumption, data, estimator, inference, and paper conclusion remain unverified. Source and interpretation are recorded in the JSON, not proved by Lean.

`examples/unsafe-control.json` is synthetic and deliberately fails. At the requested date, the only nonself candidate lies in its declared anticipation window. The target is valid but has no eligible controls; expect exit **1** and target status `no_eligible_controls` after a successful kernel check. A successful compilation certifies the rejection.

Do not write output inside the skill directory. Use a fresh directory for each run so reports and hashes cannot silently refer to stale artifacts.

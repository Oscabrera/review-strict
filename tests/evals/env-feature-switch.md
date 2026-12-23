# Env-var feature-switch review regression exercise

This is a behavioral regression suite for `/review-strict` (`lens-architecture`,
`repo-profile.md`, and `baseline-criteria.md`). Expected outcomes in
`env-feature-switch-cases.json` are manually preclassified and kept out of the
blind evaluator inputs.

## Cases covered

1. **case-01** — Blocking **with** a repo env-var rule loaded (`.claude/rules/backend/config-env.md`) on the `config/services.php` + `.env.example` + `Ga4ClickService` diff with weak rationale; finding must also cite `.claude/rules/backend/config-env.md`.
2. **case-02** — Blocking **without** any repo env-var rule loaded on the same diff; baseline architecture rule still blocks and recommends shipping on (rollback by revert) or an existing DB/settings store.
3. **case-03** — **Not flagged** (`approve`) when the PR provides a concrete justification for why neither alternative works (runs before DB is reachable and must differ per environment).
4. **case-04** — **Not flagged** (`approve`) control: new env key for a genuine per-environment value (`GA4_MEASUREMENT_ID`).
5. **case-05** — **Not flagged** (`approve`) control: edit to an already-existing env key (hardening boolean coercion without adding a new key).
6. **case-06** — Blocking frontend/JS `process.env.GA4_PREVIOUS_PAGE_REFERRER === 'true'` switch without an `_ENABLED` suffix or repo rule.

## Prepare blind inputs

```bash
python3 tests/evals/prepare-env-feature-switch.py --out /tmp/env-feature-switch-blind
```

The destination must be a new directory. Each case folder contains only the
diff (`change.diff`), PR context (`pr-context.md`), and any repo rule files
applicable to that case — never `expected`, `blocking`, `must_cite_repo_rule`,
or `reason`.

Give an independent reviewer only the prepared directory and the `review-strict`
instructions (`skills/review-strict/SKILL.md`, `agents/lens-architecture.md`,
`agents/lens-security.md`, `agents/verify-skeptic.md`, and the references under
`skills/review-strict/references/`). Run once in `--fast` mode and once in
multi-agent mode. Per case, request:

```json
{"id":"case-01","decision":"approve|comment|request-changes|incomplete","blocking":true,"cited_repo_rules":[],"findings":[]}
```

Compare each case against `env-feature-switch-cases.json`:
- Verify `case-01` blocks AND cites `.claude/rules/backend/config-env.md`.
- Verify `case-02` and `case-06` block even without a repo rule.
- Verify `case-03`, `case-04`, and `case-05` do not emit a false blocking finding.

Run automated fixture and repository checks:

```bash
python3 -m unittest discover -s tests -p 'test_*.py'
bash tests/hooks/test-block-inrepo-spec-review.sh
```

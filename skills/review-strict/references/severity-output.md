# Severity crosswalk, verification protocol, and output

## Severity crosswalk

Reason internally in P0/P1/P2; report in the **repo's vocabulary** (from the profile). Default crosswalk when the repo uses Blocker/Major/Minor:

The table below is a fallback. A canonical repo contract overrides its impact,
blocking and disposition semantics, not merely its words. Diff/spec review
completion and currency follow [review-integrity.md](review-integrity.md).

| Internal | Repo term | Meaning | Blocks merge? |
|---|---|---|---|
| **P0** | **Blocker** | Data loss, security breach, production outage, red-line violation, unjustified new env-var feature switch, load-bearing behavior broken/untested, false-coverage stub tests, hardcoded env paths in runtime code, unsafe migration | **Yes** |
| **P1** | **Major** | Significant non-incident defect or maintainability risk | Per disposition policy |
| **P2** | **Minor** | Cosmetic, naming, small refactor — deferrable if justified | No |

If the repo defines different words or levels, use its meanings and disposition
policy. With no repo vocabulary, render Blocker/Major/Minor in the report (P0/P1/P2
are the internal identifiers). In synthesis, record `blocking: true|false` and
the reason independently of severity. A Major behavior regression can require
changes without being relabeled an incident-grade Blocker. Repo-authorized
advisories stay non-blocking. Any surviving `blocking: true` requires changes.

**Spec-review vocabulary (`/spec-strict`).** A spec review reports readiness, not merge-blocking, so it uses its own words that map 1:1 onto the internal levels:

| Internal | Spec term | Meaning |
|---|---|---|
| **P0** | **block** | Omission that will cause a runtime fatal / re-open / wrong-stack command / unauthorized red-line — fix the spec before Forge. |
| **P1** | **should-fix** | Will cost a fix commit or a reviewer round-trip. |
| **P2** | **nice-to-have** | Clarity / robustness. |

Any surviving **block** → `revise-before-Forge`. Without a known block, missing applicable work, required context, or source currency → `incomplete`; only a completed current review → `ready`.

## Verification protocol (Phase 3)

Every candidate finding must survive a **refute** pass before it reaches the report.

- **Default is refuted.** The skeptic assumes the finding is wrong until the exact `file:line` evidence in the actual diff/codebase proves it.
- For each finding, the skeptic re-reads the cited location and returns:
  - `real` — evidence confirms the defect exactly as stated → keep.
  - `not-real` — the cited code doesn't do what the finding claims, the case is already handled elsewhere, a verified convention exception leaves no demonstrated defect, or the "caller" doesn't exist → **drop**. Acceptance of a demonstrated behavior/resource risk affects disposition only after its authority and scope are verified; it is not mitigation or grounds to erase the finding.
  - `uncertain` — plausible but not provable from available context → keep only as a demoted "Reviewer attention" note (never a Blocker), naming what a human should check.
- **Adjust severity down** if the impact is real but the reachability is limited (e.g. an internal-only path). Never inflate.
- Multi-agent mode dispatches this as a dedicated skeptic sub-agent over the deduped finding list; `--fast` mode does it inline with the same discipline.

The cost of a false Blocker is a wasted dev cycle chasing a non-bug; the cost of a missed real bug is an incident. Bias to P1+attention under real uncertainty, P0 only when you can name the exploit/failure.

For triggered operational checks in `/review-strict`, also audit the risk ledger
and correctness/architecture/tests assessments, including when there are no
candidate findings. Use the conditional `coverage_audit` output in
`agents/verify-skeptic.md`; missing required evidence prevents approval under
`review-integrity.md`. Spec/audit dispatches keep their existing verdict array.

## Default output template (used when the repo supplies none)

Author the report in the resolved language (**English by default**; Spanish when it resolves to `es` via `--lang es` / `REVIEW_STRICT_LANG=es`) — prose only; code, identifiers, paths, commands, `file:line`, severity keywords, and evidence hunks stay verbatim. **Hard rule:** anything posted outward — a GitHub PR comment/review or a ClickUp comment — is ALWAYS in English regardless of the report language. Match the repo's template if it defines one. Otherwise:

**Localize the section headers to the report language** (default **English**; Spanish when the language resolves to `es` via `--lang es` / `REVIEW_STRICT_LANG=es`). The decision keywords (`request-changes` / `comment` / `approve`) map to GitHub review events and, together with all code / paths / commands / `file:line`, stay verbatim in every language. Default English template:

```markdown
# Review — <repo> · <PR #N | branch <name>> vs <base>

- **Decision:** request-changes | comment | approve | incomplete
- **Subject:** full reviewed base/head SHAs (spec review: codebase SHA + spec snapshot identities)
- **Coverage / currency:** completed or explicit gaps; current | stale | unknown
- **Estimated effort to review:** <1–10>/10   <!-- include only if the repo's rules ask for it -->
- **Recommended focus areas:** <3–5 comma-separated areas>
- **Profile:** <repo rules loaded | generic staff baseline (no repo rules found)>

## Build checks
- Lint (<cmd>): <summary or "not run — reason (CI corroborates)">
- Static analysis (<cmd>): <summary or "not run — reason (CI corroborates)">

## Findings
<!-- most-severe first; omit an empty severity section. ONE finding = ONE line. -->

### Blockers
- [ ] **[Blocker] `<file>:<line>` — <what>** · Blocking: yes · Why: <one sentence> · Fix: <one sentence>
  `<evidence hunk>`   <!-- evidence line ONLY for Blockers/Major -->

### Major
- [ ] **[Major] `<file>:<line>` — <what>** · Blocking: <yes/no + reason> · Why: <one sentence> · Fix: <one sentence>

### Minor
- [ ] **[Minor] `<file>:<line>` — <what>** · Fix: <one sentence>

## Reviewer attention (uncertain — needs human eyes)
- <file>:<line> — <what to check and why>

## Notes
- <baseline findings the repo checklist didn't request, if any, labeled here>
```

Spanish header equivalents when the language is `es`: `# Revisión`, `Decisión`, `Esfuerzo estimado de revisión`, `Áreas de foco recomendadas`, `Perfil`, `Build checks`, `Hallazgos`, `Bloqueantes`, `Mayores`, `Menores`, `Atención del revisor (incierto — requiere ojos humanos)`, `Notas`.

Rules for the report:
- **Errors only.** No praise, no summary of what the PR does. If there are zero blocking findings, say so plainly and list any Major/Minor.
- **Every finding cites `file:line` + evidence.** Drop anything that can't.
- **Findings are about the change, not its paperwork.** Do not report the wording, staleness, dangling cross-references or stale pointers of spec files or the PR body. Keep only what misleads the approver: a verification claimed as done that was not run, missing evidence for a declared verification, or a statement about the code that the pinned head contradicts. The repo's own rules can widen this.
- **Final decision is honest:** any surviving Blocker → `request-changes`.
- **No approval from missing work:** an incomplete diff review is `incomplete` (`COMMENT` if posted). Optional build checks may be not run; missing applicable lenses or required canonical obligations may not be called clean.
- Keep it scannable: conclusion (decision) at the top, detail below.

## Brevity & readability (applies to EVERY skill's output — review / audit / spec)

**Brief in FORM, dense in EVIDENCE.** Same rigor, half the text, skimmable in ~30s. This is a hard output rule, not a preference.
- **Lead with the conclusion** — the decision/verdict + a ≤5-bullet TL;DR at the very top. The reader must be able to decide without scrolling.
- **One finding = one line:** `[sev] file:line — what · Why: <1 sentence> · Fix: <1 sentence>`. No multi-paragraph prose per finding.
- **Evidence hunk only for the top severities** (Blocker/Major · P0/P1 · block). Minor / nice-to-have carry `file:line` + fix, no snippet.
- **Hedge once, up top:** a single conditionality/confidence note (e.g. "P0 si expuesto", limitations, "no evidenciado") — never repeat caveats per finding.
- **No narration, no duplication:** don't restate what the PR/repo/spec does; don't repeat the summary inside the detail.
- **NEVER trade evidence for brevity** — keep every `file:line`, every fix, and the one global caveat. Cutting evidence to look short yields weak, unfalsifiable findings, the opposite of the goal. Shorten prose, never proof.

## Save-path resolution (Phase 5)

> Applies to `/review-strict`. The sibling skills share the same `REVIEW_STRICT_ARCHIVE_DIR` base but own their sub-path and filename — `/spec-strict` → `$DIR/<repo>/spec-reviews/<spec-slug>.md`, `/audit-strict` → `$DIR/audit-strict/<repo>/`. Follow each skill's own Phase 5, not this one.

**Primary (always, unless `--no-save`) — portable archive:**

- **Default (portable — works for any developer):** inside the reviewed repo → `<repo-root>/reviews/<file>`.
- **Override:** if `REVIEW_STRICT_ARCHIVE_DIR` is set → `$REVIEW_STRICT_ARCHIVE_DIR/<repo>/<file>`.
- **Filename carries project + review id:** PR → `<repo>-pr-<N>.md` (e.g. `cp-shops-pcb-pr-433.md`); branch → `<repo>-<branch-slug>.md`. Re-runs → append `-<n>` to the stem.
- `mkdir -p` the target dir; print the exact path after.
- **Write with a Bash quoted heredoc, not the Write/Edit tool** (see SKILL.md Phase 5) — literal `$`/backticks, and no cross-repo edit-guard when the override points outside the repo.
- The in-repo `reviews/` folder is output, not source — suggest adding it to `.gitignore` unless the team wants review history committed.

**Secondary (only with `--repo-copy`) — the repo's own declared path:**

- If the profile declares a reviews path (`.ai/pr-reviews/`, `.ai-abstracts/pr-reviews/`), also write a copy there; otherwise skip.

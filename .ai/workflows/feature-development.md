# Workflow: Feature Development

End-to-end workflow for delivering a feature. This mirrors `/workflows:feature`. Do not skip steps.

**Inputs come from the studio agents — this workflow does not generate them.** Before implementing,
the requirement, user stories, and test spec must already exist under `.ai/features/<slug>/`
(`requirement-spec.md`, `user-stories.md`, `test-specs.md`), produced by `/ba` and `/qa`. For an
epic: `.ai/features/<slug>/epic-breakdown.md` plus those same three files under each `<sub-feature>/`.
**If any are missing, stop and run `/ba <slug>` and `/qa <slug>` first.**

**State file:** the workflow keeps machine-maintained state at `.ai/features/<slug>/STATE.md`
(from `.ai/templates/feature-state.md`) — mode, phase checklist, task checklist, decisions,
blockers, next action. It is internal state, never a branded deliverable. Create it once
single-vs-epic is known; update it after every step, at every gate (record the outcome), and
before delegating any work.

**Resume rule (trust but verify):** if `STATE.md` already exists, this is a resume. For every
phase it marks done, verify the phase's artifact actually exists on disk (technical spec, design
spec, test report, review report, security report, e2e report, `deploy-notes.md` as applicable); re-run any
phase whose artifact is missing, then continue from the recorded next action.

1. **Understand** — Read the consumed `requirement-spec.md`, `user-stories.md`, and `test-specs.md`.
   Confirm the acceptance criteria. Ask clarifying questions if needed. (Single feature vs epic is
   decided by whether `epic-breakdown.md` exists — don't re-derive it.)
2. **Analyze** — Read the relevant existing code. Map the impact area across the layering of the
   feature's scope(s) (see each scope's `tech-specific.md`). Find reusable utilities (validation
   helpers, error types, mappers, the scope's data-access). Watch for cross-layer contracts the
   scope standards flag — e.g. a shared DB schema change must be mirrored wherever else it's mapped.
3. **Technical spec** — Write the technical spec under `.ai/features/<slug>/technical-specs/`
   (split `backend.md` / `frontend.md` if fullstack) and get it approved before touching code. For
   architectural changes, update `.ai/context/architecture.md` and write an ADR for notable decisions.
   At the approval gate, ask once whether to enable **per-task atomic commits** for the run (each
   completed task committed as `feat(<slug>): <task>`); record the decision in `STATE.md`.
   Default is off — a single commit at step 8.
4. **Implement** — Delegate implementation to a developer agent with a **fresh context**: it reads
   `STATE.md`, the approved technical spec, and the BA/QA artifacts (plus the approved design spec
   if one exists), works through the task checklist in `STATE.md` (ticking tasks off as they
   complete), and follows the recorded atomic-commit decision. The orchestrating session keeps
   ownership of every gate. Code follows all standards of the feature's scope(s) — layering,
   DI/wiring, error/response conventions, validation, and that scope's `tech-specific.md` rules.
5. **Verify** — Verify the cases in `test-specs.md` using the feature's scope gates: where a scope
   has a test runner, the delegated agent writes and runs those tests; where a scope has **none**
   (e.g. a legacy scope with no test project), it confirms a clean build and drives the affected
   flow manually (per-tenant/per-env impact noted). It records exactly what was and wasn't verified at
   `.ai/features/<slug>/test-specs/test-report.md`. Adding automated tests where a scope lacks them
   is welcome — but only counts once wired into CI.
5a. **Quality gate** — where `.claude/hooks/hooks.env` configures it, the developer agent runs
   `.claude/scripts/quality-gate.sh --base <base-branch>` in the quality gate loop of
   `developer-agent.md` (fix the cause, never weaken a check; at most 3 failing runs; its last run
   adds `--mutation`). When it returns, the orchestrating session runs the gate once more itself,
   without `--mutation` (the gate reports the mutation result recorded for this exact code, and
   says so if there is none), and records **that** run in the test report: the gate, not the
   agent's summary, says whether it passed. Still FAIL → **STOP** before the review gate and show
   the user the failures; continue
   only on their direction, or with each failure explicitly accepted (in their words, in
   `STATE.md` and the {{PR_TERM}} description). `NOT CONFIGURED` → the manual gate below applies.
   Where `TRACEABILITY_CHECK` is on, that run has a `traceability` line: acceptance criteria with
   no test case, automated test cases with no test, spec files changed since the base, and
   anything it could not check (`not checked:`, `not committed:`).
6. **Review & security gate (parallel)** — Spawn the Reviewer and security scanner concurrently
   on the same diff; reviewer saves to `.ai/features/<slug>/review-report.md`, security saves to
   `.ai/features/<slug>/security-report.md`. CRITICAL findings block the commit step.
   The reviewer reads the technical spec, `user-stories.md` and `test-specs.md` to review the diff
   against (for an epic, each sub-feature's).
7. **Document** — Update the relevant README/docs if the public behavior/API changed. Then record
   the release impact while it is fresh: write `.ai/features/<slug>/deploy-notes.md` from
   `.ai/templates/deploy-notes.md`, stamped with the **Fix version** from the spec's Source issue
   block (write `unknown — to be confirmed` if that is what it says or the field is absent — never
   guess a version), and naming the deployment-guide section it belongs in (Database,
   Configuration & infrastructure, Application: <unit>, Other deployments) so release assembly is
   deterministic. If the change needs nothing beyond the standard pipeline run, **still write the
   file** with an explicit *No deploy impact* line — release assembly must be able to tell
   "nothing to do" from "never captured". Never a secret in it: use `<placeholders>`. For an epic,
   each sub-feature writes its own inside its worktree, so it commits on the sub-feature branch.
   No new gate — the file rides the step 8 commit.
7a. **Runtime verification** — with review and security passed and the docs done, prove the
   change against a running system per `.ai/workflows/runtime-verification.md`: propose the levels the change needs (API calls, a
   browser run of the UI journeys, read-only DB checks), confirm the plan with the user once, run
   them against the configured test environment, and write
   `.ai/features/<slug>/test-specs/e2e-report.md`. A FAIL, or a planned check that did not run,
   blocks the commit unless the user explicitly accepts it (recorded in `STATE.md` and the
   {{PR_TERM}} description).
8. **Commit** — A clear {{COMMIT_CONVENTION}} message referencing the tracker ticket (e.g.
   `{{TICKET_PREFIX}}-1234: <summary>`) after user confirmation. The confirmation shows the
   quality gate result as the change's shape: verdict, diff coverage, the worst touched functions
   (complexity, coverage, CRAP), the mutation result, and every suppression and removed test line with its reason. The
   user reviews structure and names from it; the gate has already checked the measurable parts. That result must
   be the final code's: if fixes after step 5a changed it, re-run the gate and replace the test
   report's section (the change id on its first line shows which code a run measured). If atomic commits were enabled,
   present the per-task commit list for confirmation instead of creating a single commit. CRITICAL
   security findings block this step either way. Include any changes under `.claude/agent-memory/` (what the reviewer and security scanner learned; project memory is shared with the team).
   Where `TRACEABILITY_CHECK` is on, the gate result shown includes its `traceability` line: every
   gap, every criterion accepted as `none` with its reason, any spec file changed since the
   base, and every `not checked:`, `not committed:` and `orphan:` line.
9. **Report** — Generate the {{PR_TERM}} description at `.ai/features/<slug>/pr-description.md`;
    summarize what was done, test results, and any follow-up items.

**Epics:** read `epic-breakdown.md`, validate each sub-feature's artifacts exist, then run the
implement → test → review loop per sub-feature on `feature/<epic>/<sub-feature>` branches (parallel
within a dependency group), merge each into `epic/<epic>` in dependency order, and open one
{{PR_TERM}} for the epic. Isolate parallel work with **git worktrees**: first commit the epic's
planning artifacts (everything under `.ai/features/<slug>/`) onto `epic/<slug>` — worktrees are
fresh checkouts that only see committed files — then each sub-feature builds in its own checkout
under `.worktrees/<sub-feature>` (ensure `.worktrees/` is in the project's `.gitignore`), so
delegated agents never share a working tree; agents commit their outputs (code, specs, test
report) on their branch, and each worktree is removed after its branch merges. Phase F runs
the reviewer and security scanner in parallel on the full epic diff, then runtime verification on
the integrated epic branch (once — not per sub-feature), before the {{PR_TERM}}.
Track sub-feature status and dependency groups in the epic's `STATE.md`, updated per phase,
per group, and per merge.

**Gate:** each touched scope's gates must pass before step 8 — build always, plus lint/type-check/
test where the scope defines them; where a scope has no test runner, a clean build plus the
documented manual verification stands in. Where the quality gate is configured (step 5a), its
PASS is that proof; a `PASS (partial: …)` still needs the named build or tests run by hand. Epics
run it per sub-feature in its worktree (`--base epic/<slug>`, last run `--mutation`) and once
more, without `--mutation`, on the integrated epic branch before Phase F.

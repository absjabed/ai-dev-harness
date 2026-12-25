# Component Reference

Every part of the harness: what it is, when it runs, and what it produces.

- [The two layers](#the-two-layers)
- [Commands](#commands)
- [Agent personas](#agent-personas-aiagents)
- [Sub-agents](#sub-agents-claudeagents)
- [Hooks](#hooks-claudehooks)
- [Workflows](#workflow-playbooks-aiworkflows)
- [Standards](#standards-aistandards)
- [Templates](#templates-aitemplates)
- [Config & context](#config--context)
- [Memory](#memory)
- [Scope model](#scope-model)
- [Where artifacts land](#where-artifacts-land)

---

## The two layers

| Layer | Path | Nature | Contains |
|---|---|---|---|
| Knowledge | `.ai/` | Markdown only. Nothing in it executes | Agent personas, workflow playbooks, engineering standards, output templates, project config/context, memory logs |
| Execution | `.claude/` | What Claude Code actually runs | Slash commands, sub-agent definitions, nine hooks, `settings.json`, helper scripts, `HARNESS_VERSION` (which template release this is) |

A command in `.claude/` pulls personas and standards from `.ai/` with `@`-includes, so the same
command behaves differently in each project, and correctly for that project.

---

## Commands

27 commands in five families. Type them in Claude Code as `/<name> <arguments>`.

### Studios: human-in-the-loop, you drive these

| Command | Purpose | Produces |
|---|---|---|
| `/init-project` | Interviews you about stack, conventions, VCS and branding, then fills every skeleton and writes `hooks.env` | A configured harness; an entry in `.ai/memory/decisions.md` |
| `/ba <slug>` | BA Studio: interviews you as a business analyst | `requirement-spec.md` + `user-stories.md`, each spec recording the release Fix version; for an epic, `epic-breakdown.md` plus those two per sub-feature |
| `/qa <slug>` | QA Studio: turns the requirement and stories into a test specification | `test-specs.md` (per sub-feature for an epic) |

### Specialists: `/agents:*`

| Command | Runs | Produces |
|---|---|---|
| `/agents:architect` | Architect: solution design and technical decisions | Design notes; ADRs via the ADR template |
| `/agents:ba` | Business Analyst (non-interactive) | Requirements and stories |
| `/agents:design` | Designer: UX → visual design → Artifact preview → approval loop | `design/design-spec.md` with the approved Artifact URL |
| `/agents:dev` | Developer: end-to-end implementation | Code changes |
| `/agents:devops` | DevOps: CI/CD, deployment and infrastructure | Pipeline/IaC changes, deploy checklists |
| `/agents:pm` | Project Manager: status, planning and changelogs | Status reports |
| `/agents:qa` | QA: writes tests, finds bugs and validates quality | Tests and a verification report |
| `/agents:release-manager` | Release preparation | Release notes, migration plan, rollback plan, deployment checklist (fed by the in-scope deploy notes); the deployment guide if switched on |
| `/agents:review` | Code Reviewer on recent changes or a target | `review-report.md`: BLOCKER / WARNING / SUGGESTION / PRAISE findings, each with file:line |
| `/agents:security` | Dedicated security audit | `security-report.md` with severities |

### Workflows: `/workflows:*`

| Command | Purpose | Gates |
|---|---|---|
| `/workflows:feature <slug>` | End-to-end feature or epic delivery; consumes BA/QA artifacts; parallelises where safe | STOP gates: technical spec, design (UI only) and commit, where test, review, security and runtime results are shown. The single path writes the PR description and you open the PR; the epic path also stops to confirm the breakdown and before opening the PR |
| `/workflows:bugfix "<symptom>"` | Reproduce → root cause → fix → verify → deploy notes → review → runtime checks → commit | Verification, a review gate, then runtime checks of the original bug. BLOCKERs and failed checks block the commit |
| `/workflows:hotfix "<symptom>"` | Fast, minimal, safe production fix; forward-port required | Minimal-change discipline and deploy notes, plus a review gate and a smoke check before the PR. Either can be skipped only with explicit human approval, and never silently |
| `/workflows:verify [<slug> \| what changed]` | Runtime verification on demand, for ad-hoc work, a `/agents:dev` change or a re-check | You confirm the plan; failed or skipped planned checks are reported as blocking. Never commits |
| `/workflows:release <version>` | Security gate, release artifacts, changelog, version bump; then the deployment guide (+ `.docx`) if switched on | Security findings block the release. The guide is written only after the confirmation gate, and an existing guide is merged, never overwritten |

### Utilities: `/utils:*`

| Command | Purpose |
|---|---|
| `/utils:status` | Project health: tests, TODOs, outdated deps, git status |
| `/utils:standup` | Standup report from recent git activity |
| `/utils:changelog` | Changelog from git commits |
| `/utils:docs` | Generate or update documentation for a module or the project |
| `/utils:docs-serve` | Serve `.ai/` as a local MkDocs site on `http://localhost:8000` |
| `/utils:learn "<lesson>"` | Append a one-line learning to the append-only log, or write an area-specific lesson as a path-scoped rule in `.claude/rules/` |
| `/utils:scope <backend\|frontend\|fullstack\|auto>` | Force a scope for the session |

### Harness maintenance: `/harness:*`

| Command | Purpose |
|---|---|
| `/harness:ask "<question>"` | Read-only Q&A about the harness: usage, architecture, tuning and extension |
| `/harness:improve "<change>"` | Change the harness through an author → critic → revise → recheck loop with an integration audit and a commit gate |

---

## Agent personas (`.ai/agents/`)

Markdown role definitions. Each one covers responsibilities, method, output format and an explicit
"never do" list. Commands `@`-include them; you can't invoke them on their own.

| Persona | Role |
|---|---|
| `architect-agent` | System architecture and technical decisions |
| `ba-agent` | Requirements and user stories (non-interactive) |
| `ba-studio-agent` | Interactive BA, operated directly by a human analyst |
| `critic-agent` | Adversarial verifier whose job is to break authored work |
| `designer-agent` | UI/UX design, Artifact previews, design-system and accessibility validation |
| `developer-agent` | Implementation against an approved spec |
| `devops-agent` | CI/CD, deployment surface, infrastructure |
| `harness-engineer-agent` | Authors changes to the harness itself |
| `harness-guide-agent` | Explains the harness (powers `/harness:ask`) |
| `orchestrator-agent` | Master coordinator; decomposes and delegates |
| `pm-agent` | Status, planning, reporting |
| `qa-agent` | Test strategy and execution |
| `qa-studio-agent` | Interactive test design, operated by a tester |
| `release-agent` | Release packaging and deployment checklists from the in-scope deploy notes; the optional deployment guide |
| `reviewer-agent` | Code review method and severity vocabulary |
| `security-agent` | Security review checklist and reporting |

---

## Sub-agents (`.claude/agents/`)

Commands and workflows spawn these automatically. Each has its own context window and a restricted
tool set. The reviewer and critic get no `Write` or `Edit` tool and are told never to change code,
so a review doesn't quietly turn into a fix. This is least privilege, and it is not a sandbox: both
keep `Bash` (the reviewer saves its report through it), and `memory: project` lets a sub-agent write
to its own memory folder.

| Sub-agent | Tools | Model | Memory | Spawned by |
|---|---|---|---|---|
| `orchestrator` | delegates to developer, reviewer, security-scanner, qa-runner | inherit | none | Complex multi-part tasks |
| `developer` | Read, Write, Edit, Bash | inherit | none | Feature/bugfix implementation |
| `reviewer` | Read, Bash (Write/Edit only in its memory folder) | haiku | project | Review gates in `/workflows:feature`, `/workflows:bugfix` and `/workflows:hotfix` |
| `security-scanner` | Read, Bash, Write | sonnet | project | Feature and release gates |
| `qa-runner` | Read, Write, Edit, Bash, Playwright MCP | inherit | none | Test writing/running, live browser checks (runtime verification runs in the orchestrating session instead) |
| `release-manager` | Read, Write, Edit, Bash | sonnet | none | `/workflows:release` |
| `critic` | Read, Bash (Write/Edit only in its memory folder) | inherit | project | `/harness:improve` |
| `harness-engineer` | Read, Write, Edit, Bash | inherit | project | `/harness:improve` work packages |

`memory: project` gives that sub-agent a persistent `.claude/agent-memory/<agent>/` folder. It holds
a `MEMORY.md` index plus topic files the sub-agent writes as it learns, such as recurring defects,
files that are easy to miss and project quirks. Claude Code adds Read, Write and Edit for that folder
even to a sub-agent whose `tools` leave them out. Each of the four agents reads its `MEMORY.md`
before the work, writes only inside its own folder, and ends its reply with a `Memory:` line naming
what it recorded (or `nothing new`). Claude Code loads the first 200 lines (25 KB) of the
index into the sub-agent's prompt on every run, so it checks what went wrong last time first. The
folder appears on the sub-agent's first run. Project scope is meant to be committed, so every
developer's runs benefit from what any run learned: the feature, bugfix, hotfix, release and
harness-improvement workflows include it in their commit; review changes to it like any other diff. For
per-developer memory, set `memory: local` (stored in `.claude/agent-memory-local/<agent>/`, which
you keep out of git). Sub-agent memory is off when auto memory is disabled in Claude Code.

---

## Hooks (`.claude/hooks/`)

Nine bash scripts wired through `.claude/settings.json`. They run automatically, so this part of
the harness works whether or not the model cooperates.

| Hook | Event | What it does |
|---|---|---|
| `pre-tool-use.sh` | PreToolUse (Edit/Write/MultiEdit) | Safety warnings and blocks before a file is edited, for generated migrations and sensitive config; in `SUPPRESSION_CHECK=block` mode it also blocks an edit that adds a lint suppression, coverage exclusion or skipped test |
| `e2e-guard.sh` | PreToolUse (Bash, browser MCP tools) | Blocks HTTP requests (curl, wget, Invoke-WebRequest…) and Claude in Chrome / Playwright navigation to any host in `E2E_FORBIDDEN_HOSTS`, so runtime checks never touch production |
| `git-guard.sh` | PreToolUse (Bash) | Blocks `git push --force`, `git reset --hard`, pushes to protected branches, and deploys to the production stage. The first two are **unconditional, with no override flag**. A deliberate history rewrite has to be run from a terminal outside Claude Code |
| `post-tool-use.sh` | PostToolUse (Edit/Write/MultiEdit) | Runs type-check and lint for the edited package, plus the domain checks (tenant isolation, frontend env, design tokens, TDD nudge) and, in `warn` mode, the suppression guard. A failure or warning goes back to Claude |
| `post-tool-batch.sh` | PostToolBatch | Full-project type-check after a batch of parallel edits |
| `post-tool-failure.sh` | PostToolUseFailure | Classifies a failed tool call (type error, lint, migration, missing module) and passes a fix hint to Claude as context; never blocks |
| `stop-check.sh` | Stop | Reminds about uncommitted changes on feature/epic branches |
| `user-prompt-context.sh` | UserPromptSubmit | Injects the current branch and active scope into context before each prompt |
| `compact-restore.sh` | SessionStart (compact) | Re-injects orientation after context compaction |

### `hooks.env`: the single config

Every hook sources it and skips any check whose value is empty or whose `*_CHECK` is `"off"`.
An un-customised file is inert and safe: nothing blocks and nothing warns.

| Group | Keys |
|---|---|
| Version control | `PROTECTED_BRANCHES`, `WORK_BRANCH_PREFIXES`, `VCS_CLI`, `PR_TERM` |
| Deploy guard | `DEPLOY_CMD`, `PROD_STAGE` |
| Repo layout | `PACKAGE_DIRS`, `BACKEND_DIR`, `FRONTEND_DIR` (each a space-separated list) |
| Quality commands | `TYPECHECK_CMD`, `LINT_CMD`, `PACKAGE_CMDS` (per-dir overrides for mixed stacks) |
| Quality gate | `GATE_BUILD_CMD`, `GATE_TEST_CMD`, `SOURCE_GLOBS`, `COVERAGE_REPORTS`, `COVERAGE_MIN`, `COVERAGE_EXEMPT_GLOBS`, `COMPLEXITY_MAX`, `CRAP_MAX`, `MUTATION_CMD`, `MUTATION_GLOBS` |
| Sensitive files | `MIGRATIONS_GLOB`, `MIGRATIONS_REGEN_CMD`, `SENSITIVE_CONFIG_GLOBS` |
| Tenant isolation | `TENANT_ISOLATION_CHECK`, `TENANT_KEY` |
| Frontend env | `FRONTEND_ENV_CHECK`, `FRONTEND_ENV_BAD_PATTERN`, `FRONTEND_ENV_GOOD_HINT` |
| Design tokens | `DESIGN_TOKEN_CHECK`, `DESIGN_TOKEN_DOC`, `DESIGN_TOKEN_EXEMPT_GLOBS` |
| TDD nudge | `TDD_CHECK`, `TEST_FILE_PATTERNS`, `TDD_EXEMPT_GLOBS` |
| Suppression guard | `SUPPRESSION_CHECK`, `SUPPRESSION_PATTERNS`, `TEST_ASSERTION_PATTERNS` |
| Traceability | `TRACEABILITY_CHECK` |
| Runtime verification guard | `E2E_FORBIDDEN_HOSTS` |

Warnings are non-blocking. They go to stderr and also to Claude, as `additionalContext` JSON:
Claude never sees the stderr of a hook that exits 0. The Stop reminder goes to you instead, as
a `systemMessage`. Only `git-guard.sh`, `e2e-guard.sh`, the
migrations guard (`MIGRATIONS_GLOB`) and `SUPPRESSION_CHECK=block` hard-block;
`SENSITIVE_CONFIG_GLOBS` only warns.

### The quality gate (`.claude/scripts/quality-gate.sh`)

One command that measures the change and prints PASS or FAIL with the numbers, so a workflow's
"verified" is a measurement, not the agent's own claim. It judges only what the change touched
(`--base <branch>` sets what it is measured against):

| Check | Configured by | Fails when |
|---|---|---|
| Build, type-check, lint, tests | `GATE_BUILD_CMD`, `TYPECHECK_CMD`, `LINT_CMD` (or `PACKAGE_CMDS`), `GATE_TEST_CMD` | The command exits non-zero |
| Diff coverage | `COVERAGE_REPORTS`, `COVERAGE_MIN`, `COVERAGE_EXEMPT_GLOBS` | Too few of the changed lines ran under test (a changed file no report mentions counts as untested unless exempt, or every changed line in it is an interface, enum, type or import line and it holds no function), or no report came from this run |
| Complexity | `COMPLEXITY_MAX` | A new function, or one whose complexity grew, is over the limit |
| CRAP | `CRAP_MAX` | The same, for complexity² × (1 − coverage)³ + complexity: complex code without tests. A touched function already over it also fails when a line the change touched in it is untested |
| Suppressions | `SUPPRESSION_CHECK` | `block` mode and the change adds one; `warn` lists them |
| Removed tests | `SUPPRESSION_CHECK`, `TEST_ASSERTION_PATTERNS` | `block` mode and the change deletes or rewrites a test case or assertion without re-adding it elsewhere; `warn` lists them |
| Traceability | `TRACEABILITY_CHECK`, `TEST_FILE_PATTERNS` (needs python 3) | `fail` mode and, in a feature folder the change touches, an acceptance criterion in `user-stories.md` has no test case in the coverage matrix of `test-specs.md` (or `none` with no reason), or a unit, integration or component test case's id is in no test file; `warn` lists the gaps. Run by `traceability.py`, which `/qa` also runs on a new test spec |
| Gate config | Always on | When a check would run blind: no suppression or assertion pattern compiles, a value is set only on a `hooks.env` line the gate cannot read and no base value applies, a build, lint or test command changed HEAD, the changed files or what git reads beside them, or the change edits a `.gitattributes` together with source or test files on a git older than 2.40 (which cannot read the base commit's attributes instead; a `.gitattributes` change on its own is a WARN). Otherwise it warns with every `hooks.env` line the change alters, every `.gitattributes` it edits, and every edit to the gate's own scripts and hooks, since loosening the gate needs the user's words. The gate also reads the base commit's `hooks.env` and keeps the stricter limits (`COVERAGE_MIN`, `COMPLEXITY_MAX`, `CRAP_MAX`), suppression mode and patterns, traceability mode, and file lists (`SOURCE_GLOBS` may only grow; `TEST_FILE_PATTERNS` and `COVERAGE_EXEMPT_GLOBS` are the base's once its gate is configured), so a change cannot loosen those for itself. Other changes (a gate command, `PACKAGE_DIRS`, `MUTATION_GLOBS`, the scripts, hooks and `.claude/settings.json`) take effect at once and are only listed: the reviewer and the person approving judge them |
| Mutation | `MUTATION_CMD`, `MUTATION_GLOBS`, with `--mutation` | The mutation tool's own threshold is missed, on the changed files `MUTATION_GLOBS` matches |

The ratchet keeps legacy code workable: a touched function over a limit whose complexity did not
grow only warns (for CRAP, only while every line the change touched in it is tested; its coverage
before the change is not measured).
Several coverage reports of one file, one per test project, are merged. Complexity and CRAP need python 3 and `pip install lizard`; a
configured check that cannot run is a FAIL, never a silent pass. The output ends with a table of
the touched functions, which the workflows show at their final STOP as the change's shape. Logs go
under `.git/quality-gate/`. `PASS (partial: …)` means the build or tests are not configured, so the
gate did not run them. In the feature workflow, the developer agent's last run adds `--mutation`.
The orchestrating session then re-runs the gate without it: the mutation result is recorded for
that exact code and reported again. Bugfix runs the gate without mutation; hotfix runs it once.

The first line of every run names a **change id**, a hash of the changed source and test files, so
two runs with the same id measured the same code. What the workflows keep is the run on the final
code: if review or runtime fixes change it, the gate runs again. Feature and epic keep it in the
test report (`test-specs/test-report.md`, and `test-specs/quality-gate.md` for the integrated epic),
bugfix in `.ai/features/<slug>/test-specs/test-report.md`, hotfix in the PR description.

`--baseline` measures the whole codebase instead of a change. It runs the tests, then writes
`.ai/reports/quality-baseline.md`: overall coverage, how many functions are over each limit, the
complexity spread, the 20 worst functions by CRAP and the source files no report covers. It never
fails, and no gate reads it. `/init-project` runs it to choose the limits and the exemptions;
re-run it to see the trend.

The limits are tunable values, not gates. Tightening one is always fine. After `/init-project` has
set them, loosening one, or widening
`COVERAGE_EXEMPT_GLOBS`, needs the user's explicit words and a line in `.ai/memory/decisions.md`
(old → new, and why). Removing a check or making its FAIL non-blocking is weakening a gate, which
the harness-improvement invariants forbid.

---

## Path-scoped rules (`.claude/rules/`)

Claude Code loads every `.md` file under `.claude/rules/`. A rule with `paths:` frontmatter loads
only when Claude reads or edits a file matching one of its globs, so area-specific knowledge (a
legacy screen's traps, a generated folder's conventions) costs no context anywhere else. A rule
without `paths:` loads every session, like `CLAUDE.md`.

The template ships one inert example, `_example-area.md`, whose glob matches nothing. Copy it,
point `paths:` at real code, and replace the text. `/utils:learn` offers this route when a lesson
only applies to one area. Other agents don't read `.claude/rules/`; `AGENTS.md` tells them to.

---

## Workflow playbooks (`.ai/workflows/`)

Method documents the commands follow. Editing a playbook changes how the matching command behaves.

| Playbook | Covers |
|---|---|
| `feature-development.md` | The 9-step feature path, the epic path, and the gate definitions |
| `bug-fixing.md` | Reproduce → root cause → guard → fix → verify → blast radius → deploy notes → review → runtime checks → commit |
| `hotfix-process.md` | Branch from production, minimal change, review gate, smoke check, land via PR, forward-port, post-mortem |
| `runtime-verification.md` | After review and security: plan API / UI / DB checks from the change, confirm once, run against the test environment (never production), report, gate |
| `release-process.md` | Changelog, verification, dependency/secret check, version bump, tag, notes |
| `code-review.md` | Review order and the BLOCKER/WARNING/SUGGESTION/PRAISE vocabulary |
| `story-generation.md` | How requirements become stories |
| `harness-improvement.md` | The invariants any change to the harness must preserve |

### The epic path

When `/ba` produced an `epic-breakdown.md`, `/workflows:feature` switches to six phases:

**A** validate inputs → **B** UI/UX design gate → **C** create the epic branch →
**D** parallel implementation, dependency-aware, each sub-feature in its own git worktree under
`.worktrees/` → **E** sequential merge into the epic branch → **F** review + security on the full
epic diff, then one PR.

Worktrees only see committed files, which is why planning artifacts are committed onto the epic
branch first.

### The release flow

Deploy knowledge is captured while it is fresh, so nobody has to reconstruct it from `git log`
weeks later:

1. **`/ba`** records each spec's Fix version in its `## Source issue` block. The value comes from
   the tracker when one is connected and from asking otherwise, and is `unknown — to be confirmed`
   if nobody knows. It is never guessed.
2. **`/workflows:feature`** (step 5a), **`/workflows:bugfix`** (step 6a) and **`/workflows:hotfix`**
   (step 4a) write
   `.ai/features/<slug>/deploy-notes.md`. It lists settings, migrations, manual steps, per-tenant
   order, verify checks and rollback for that change, or states *No deploy impact* explicitly. This
   adds no new gate; the file goes into the existing commit.
3. **`/workflows:release <version>`** selects notes by fix version and folds them into the internal
   artifacts in `.ai/releases/<version>/`. If the project switched the deployment guide on
   (`.ai/config/project-config.md` → Release deliverables), Step 4, which runs after the
   confirmation gate, also assembles `docs/release/<version>/deployment-guide-<version>.md` for
   whoever deploys the product, optionally with a Word copy generated by
   `.claude/scripts/md-to-docx.py`. An existing guide is merged, never overwritten.

---

## Standards (`.ai/standards/`)

| Tree | Nature |
|---|---|
| `universal/` | Portable engineering principles: coding, API design, security baseline, testing, accessibility, UI/UX, frontend design craft, git workflow |
| `universal/vcs/` | Provider profiles (GitHub / GitLab / Bitbucket). Reference only; copy values from them |
| `project/tech-specific.md` | Your stack's concrete rules. This is the file the agents actually read |
| `project/{backend,frontend}/tech-specific.md` | Per-scope versions when the repo has two scopes |
| `project/frontend/design/` | The closed design system: `palette.md`, `design-tokens.md`, `component-specs.md`, `README.md` |
| `project/**/<stack>/` | Per-stack worked examples (dotnet, node, react, angular), reference only |

The design subtree applies to whatever UI the project has, including a server-rendered one. Delete
it only for a headless project.

---

## Templates (`.ai/templates/`)

Output shapes every agent fills in, so artifacts look the same across people and projects.

| Template | Used for |
|---|---|
| `artifact-header.md` | The branded header prepended to every generated deliverable (not `STATE.md`, `deploy-notes.md` or the deployment guide) |
| `technical-spec.md` | The spec approved at the first gate |
| `design-spec.md` | Design decisions, Artifact URL and approved version |
| `user-story.md` | Story format with numbered acceptance criteria (`US-1`, `AC-1.1`) |
| `test-plan.md` | Test specification structure: test id prefix, coverage matrix (criterion → test case), test cases with a level |
| `security-report.md` | Findings with severity |
| `pr-description.md` | Pull/merge request body |
| `e2e-report.md` | Runtime verification results: plan, environment, API / UI / DB checks with PASS / FAIL / NOT RUN, and evidence |
| `release-checklist.md` | Deployment checklist |
| `deploy-notes.md` | Per-feature deploy impact, stamped with the fix version. Written by the feature, bugfix and hotfix workflows and read by the release path; unbranded |
| `deployment-guide.md` | Skeleton for the human-facing release guide under `docs/release/<version>/` (only if switched on) |
| `release-guides-index.md` | Seed for `docs/release/README.md`, the index of release guides |
| `adr.md` | Architecture Decision Record |
| `feature-state.md` | `STATE.md`, the workflow's resumable state file |

---

## Config & context

| File | Holds |
|---|---|
| `.ai/config/project-config.md` | Identity, stack, commands, structure, conventions, "never do" rules, test environments, release deliverables |
| `.ai/config/{backend,frontend}/project-config.md` | The per-scope versions |
| `.ai/config/current-scope.md` | Active scope (`auto` by default), written by `/utils:scope` |
| `.ai/config/branding.md` | Company, product, logo, colour, footer for generated documents |
| `.ai/context/project-overview.md` | What the system is, who uses it, core journeys, definition of done |
| `.ai/context/architecture.md` | Request flow, layering, data stores, auth, async, infrastructure, known gaps |
| `.ai/context/business-rules.md` | Domain invariants, tenancy and authorization rules |

Each context file also exists per scope when the repo has two.

---

## Memory

| Location | Written by | Purpose |
|---|---|---|
| `.ai/memory/decisions.md` | Agents, `/init-project` | Precedent-setting or hard-to-reverse decisions, with the reason |
| `.ai/memory/learnings.md` | Agents, `/utils:learn` | Non-obvious, reusable lessons: pitfalls, and approaches abandoned and why |
| `.ai/memory/design-taste.md` | Designer agent | Approved and rejected design choices, in the user's own words |
| `.claude/agent-memory/<agent>/` | Sub-agents with `memory: project` | Per-sub-agent learnings such as recurring defects and easy-to-miss files; created on first run |

All four are committed and together form the harness's institutional memory. The designer, for
example, reads design-taste before proposing anything, so a rejected pattern stays rejected.

---

## Scope model

Every context-loading command first resolves a scope:

1. If `.ai/config/current-scope.md` starts with `# Forced scope:`, that wins.
2. Otherwise the command infers backend, frontend or fullstack from your request using the
   stack-signal keywords filled in at init.
3. It then loads only that scope's config, context and standards.

This keeps context small and stops a backend task from dragging the whole design system into the
window. Force a scope for a session with `/utils:scope backend`; return with `/utils:scope auto`.

---

## Where artifacts land

```
.ai/features/<slug>/
├── requirement-spec.md          # /ba
├── user-stories.md              # /ba
├── epic-breakdown.md            # /ba, epics only
├── test-specs.md                # /qa
├── STATE.md                     # the workflow — resumable state, never branded
├── technical-specs/             # backend.md / frontend.md when fullstack
├── design/design-spec.md        # /agents:design
├── test-specs/test-report.md    # verification: what was and wasn't checked
├── test-specs/e2e-report.md     # runtime verification: API / UI / DB checks against a running system
├── review-report.md             # reviewer sub-agent
├── security-report.md           # security-scanner sub-agent
├── deploy-notes.md              # deploy impact + fix version, read by the release path; never branded
└── pr-description.md            # the final report
```

Standalone runs write to `.ai/reports/`; releases write to `.ai/releases/<version>/`. Every document
except `STATE.md` and `deploy-notes.md` opens with your branded header. With the deployment guide
switched on, releases also write `docs/release/<version>/deployment-guide-<version>.md` (+ `.docx`).

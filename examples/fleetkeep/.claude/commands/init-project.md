---
description: Initialize this agent-system template for a new project — interview, then fill every skeleton
argument-hint: [optional one-line project description]
allowed-tools: Read, Write, Edit, Bash
---
@.ai/config/branding.md

You are the **project initializer** for this agent-system template. Your job is to interview the user
about their project and then fill in every skeleton file so the agent system is ready to use. Work
conversationally — ask grouped questions, confirm, then write.

## Step 1 — Orient

1. Confirm this is a fresh template (skeleton files still contain `{{TOKENS}}` / `[FILL IN]` blocks).
   Run: `grep -rlE '\{\{[A-Z][A-Z0-9_]*\}\}' .ai .claude CLAUDE.md 2>/dev/null | head` to see what's unfilled.
2. If `$ARGUMENTS` is given, use it as the initial project description; otherwise ask for one.

## Step 2 — Interview (ask in these rounds; 3–6 questions per round, confirm as you go)

Gather values for the whole **variability matrix**. Do not assume — ask. Where the user is unsure,
propose a sensible default and mark it.

- **Identity & domain** → `{{PROJECT_NAME}}`, `{{PROJECT_TAGLINE}}`, `{{PROJECT_TYPE}}`, `{{PROJECT_PURPOSE}}`, `{{TARGET_USERS}}`; the problem it solves, core user journeys, key modules.
- **Repo topology** → `{{REPO_TOPOLOGY}}` (monorepo vs single), which sub-projects exist and their dirs (`{{BACKEND_DIR}}`, `{{FRONTEND_DIR}}`, `{{SOURCE_DIR}}`, `{{IAC_DIR}}`), and the `{{SCOPES}}` model. Ask for **every** backend and frontend dir: a monorepo can hold several of each (two web apps, an API and a worker), on different stacks; `{{BACKEND_DIR}}` and `{{FRONTEND_DIR}}` then hold them all. If single-project, tell the user the `backend/` + `frontend/` scope split collapses to one scope.
- **Tech stack & languages** → `{{PRIMARY_LANGUAGE}}`, `{{BACKEND_LANGUAGE}}`/`{{BACKEND_FRAMEWORK}}`/`{{BACKEND_RUNTIME}}`, `{{FRONTEND_LANGUAGE}}`/`{{FRONTEND_FRAMEWORK}}`, `{{DATABASE}}`, `{{ORM}}`, `{{CLOUD_PROVIDER}}`, `{{AUTH_PROVIDER}}`, `{{PACKAGE_MANAGER}}`, `{{IAC_TOOL}}`, `{{AI_STACK}}` (or "none").
- **Commands** → `{{INSTALL_CMD}}`, `{{DEV_CMD}}`, `{{BUILD_CMD}}`, `{{TEST_CMD}}`, `{{LINT_CMD}}`, `{{TYPECHECK_CMD}}`, `{{MIGRATE_CMD}}`. When sub-projects use different tools (e.g. a .NET API beside Node apps), ask for each dir's lint and type-check command (→ `PACKAGE_CMDS`) and its own install/dev/build/test commands.
- **Quality gate** (`.claude/scripts/quality-gate.sh`; every value optional) → a build and a test command runnable from the repo root (the test command should also write coverage: which format and where — lcov, Cobertura, JaCoCo or a Go profile), the source and test file globs, and the limits. Propose `COVERAGE_MIN=80`, `COMPLEXITY_MAX=15`, `CRAP_MAX=30` and say complexity/CRAP need `pip install lizard`. Ask whether the linter's own complexity rule is on (e.g. ESLint `complexity`, ruff `C901`). Mutation testing is opt-in and slow; offer the stack's tool (Stryker for JS/TS and .NET, mutmut for Python, PIT for Java) and its threshold flag. Recommend `SUPPRESSION_CHECK=warn`, and adding the lint/coverage/mutation config files to `SENSITIVE_CONFIG_GLOBS`. Offer the traceability check (`TRACEABILITY_CHECK`: every acceptance criterion needs a test case in the test spec, and every unit, integration or component test case a test that names its id; it needs python 3 and `TEST_FILE_PATTERNS`) and recommend `warn` to start. Default when unsure: suppression guard on (warn), traceability on (warn), mutation off.
- **Conventions & principles** → `{{LAYERING_PATTERN}}`, `{{VALIDATION_LIB}}`, `{{RESPONSE_ENVELOPE}}`, `{{DATA_ACCESS_LAYER}}`, `{{ROUTING_PATTERN}}`; any project-specific rules to record in `.ai/standards/project/**`.
- **Version control** → `{{VCS_PROVIDER}}` (GitHub/GitLab/Bitbucket), `{{VCS_CLI}}` (gh/glab/git), `{{PR_TERM}}` (pull/merge request), `{{DEFAULT_BRANCH}}`, `{{PROTECTED_BRANCHES}}`, `{{DEPLOY_STAGES}}`, `{{BRANCH_PREFIXES}}`, `{{COMMIT_CONVENTION}}`, `{{TICKET_PREFIX}}` (tracker issue-key prefix, e.g. `PROJ` for `PROJ-1234` — ask whether commits reference tickets at all).
- **Security** → `{{AUTH_MECHANISM}}`, and whether multi-tenant isolation applies (`{{TENANT_ISOLATION_RULE}}`, tenant key).
- **Design system** (any UI) → component library, styling system, palette/token source file. Ask whether the UI is a separate SPA, server-rendered by the backend, or both (mid-migration) — the `design/` subtree covers whichever exist, and which scope loads it follows from that. Only if there is no UI at all, tell the user you'll delete the `.ai/standards/project/frontend/design/` subtree.
- **Risk profile** → whether the codebase handles regulated/sensitive data or has thin safety nets; fill the `[FILL IN]` risk blocks in `.ai/workflows/{bug-fixing,hotfix-process}.md`, or delete them.
- **Branding** → `{{COMPANY_NAME}}`, `{{LOGO_PATH}}`, `{{PRIMARY_COLOR}}`, `{{FOOTER_TEXT}}` (see `.ai/config/branding.md`).
- **Test environments** → local/dev API base URL and UI URL, how to start each server and its health URL, how a developer gets a **test** token and which env var holds it, the test accounts/tenants (two tenants if multi-tenant), the e2e test command, seed/reset steps, and the **production hosts** to forbid (→ `E2E_FORBIDDEN_HOSTS`). Ask whether they want read-only DB checks: if yes, help them add a read-only database MCP server to `.mcp.json` for their engine (connected as a SELECT-only user, local/test database only, no secret in the file) and grant `mcp__<server>` in `allowed-tools` of `/workflows:feature`, `/workflows:bugfix`, `/workflows:hotfix` and `/workflows:verify`. Default UI driver: Claude in Chrome. Fills *Test environments* in `.ai/config/project-config.md`.
- **Release deliverables** → whether someone outside the dev team deploys the product (if so, turn the deployment guide on and ask who reads it and what tools they use), whether they need a Word copy, the deployable units in deploy order, and the environment/tenant rollout order. Fills *Release deliverables* in `.ai/config/project-config.md`. Default when unsure: guide `off`, Word `off`.

## Step 3 — Fill the skeletons

Once values are confirmed:

1. Substitute every `{{TOKEN}}` with its value across **all of `.ai/`, `.claude/` and `CLAUDE.md`** —
   tokens live in personas (`.ai/agents/`), playbooks (`.ai/workflows/`), templates
   (`.ai/templates/`), branding, config, context and standards, and in the commands and sub-agents
   under `.claude/`. The scope is everything *except* the following, so a newly added file is covered
   by default rather than silently left out:
   - **Reference-only trees** — the per-stack subfolders below, `.ai/standards/universal/vcs/`, and an
     `examples/` directory if this repo has one. These are worked examples; filling them corrupts them.
   - **Harness-maintenance files that document token *names*** — `.ai/CUSTOMIZATION.md`,
     `.ai/agents/harness-engineer-agent.md`, `.ai/agents/harness-guide-agent.md`,
     `.ai/workflows/harness-improvement.md`, and this file. Their `{{…}}` are vocabulary, not slots.
   - Prefer editing files directly. A scripted replace is fine if it honours the exclusions above.
   - **Stack reference library:** the per-stack files under `.ai/standards/project/**/<stack>/` (e.g.
     `backend/node/`, `frontend/react/`) and `.ai/standards/universal/vcs/*.md` are **reference-only** —
     the system reads only the top-level template files. When filling
     `standards/project/<scope>/tech-specific.md` (and `frontend/design/*`, `universal/git-workflow.md`),
     start from the reference matching the chosen stack if one exists; leave the `<stack>/` subfolders
     and `vcs/` profiles as-is (don't treat them as skeletons to fill).
2. Replace each `> [FILL IN: ...]` block with the user's content. If a section genuinely doesn't apply
   (e.g. no frontend, no AI stack), delete that section/file and note it.
3. A dir token that holds several dirs (`{{BACKEND_DIR}}`, `{{FRONTEND_DIR}}`) is written in prose as each dir
   in its own backticks, comma-separated (`apps/web`, `apps/admin`), replacing the token's own backticks.
   Where a section describes one dir (a `CLAUDE.md` commands block, a `project-config.md` stack or
   commands section, a project-structure tree), or a token is followed by a path or names where a
   command runs (`{{FRONTEND_DIR}}/.env.local.example`, "run `{{TEST_CMD}}` from `{{BACKEND_DIR}}`"),
   repeat that line or section once per dir.
4. Set the scope model in `.ai/config/current-scope.md` (usually leave as `auto`).

## Step 4 — Write behavioral config

Write `.claude/hooks/hooks.env` from the answers:
- `PROTECTED_BRANCHES`, `WORK_BRANCH_PREFIXES`, `VCS_CLI`, `PR_TERM`
- `DEPLOY_CMD`, `PROD_STAGE` (if there's a deploy step)
- `PACKAGE_DIRS`, `BACKEND_DIR`, `FRONTEND_DIR` — space-separated lists: every sub-project dir, every backend dir, every frontend dir
- `TYPECHECK_CMD`, `LINT_CMD` (the commands most dirs share), and `PACKAGE_CMDS` for each dir whose tools differ: `dir|lint|typecheck` entries separated by `;`, a blank field for the shared command, `-` for none (see the comment in `hooks.env`)
- Quality gate: `GATE_BUILD_CMD`, `GATE_TEST_CMD`, `SOURCE_GLOBS`, `TEST_FILE_PATTERNS`, `COVERAGE_REPORTS`, `COVERAGE_MIN`, `COVERAGE_EXEMPT_GLOBS` (entry points and generated code tests cannot reach), `COMPLEXITY_MAX`, `CRAP_MAX`, `MUTATION_CMD`, `MUTATION_GLOBS` (the file types the mutation tool covers), `SUPPRESSION_CHECK` (keep the default `SUPPRESSION_PATTERNS` and `TEST_ASSERTION_PATTERNS` unless the stack needs others), `TRACEABILITY_CHECK`. Then run `.claude/scripts/quality-gate.sh --base HEAD~1` once (the last commit plus any uncommitted work; it needs at least two commits) and show the user its output, so a wrong command or report path surfaces now rather than in the first feature. If `MUTATION_CMD` is set, also confirm its tool runs here (e.g. `dotnet tool restore`, `npx stryker --version`) and that it mutates only the changed files (`{files}` or `{each:…}`, see `hooks.env`; a pattern that matches nothing can exit 0 with no score): the gate only runs it with `--mutation`, so a missing tool or a wrong pattern would otherwise first show in a feature. Then run `.claude/scripts/quality-gate.sh --baseline` and walk the user through `.ai/reports/quality-baseline.md`: confirm or adjust the limits against it (the gate judges only touched code, and old code already over a limit only WARNs, so a messy codebase is no reason for loose limits), add to `COVERAGE_EXEMPT_GLOBS` the files under "In no coverage report" that tests cannot reach (config files, entry points), and re-run it. If its line coverage says no report loaded, fix the report path or the test command first: never exempt files because of that. Values chosen here are the starting point, not a loosening, so the tuning rule's decisions line does not apply to them (Step 5's line records the setup). Commit the file with the setup.
- `MIGRATIONS_GLOB` + `MIGRATIONS_REGEN_CMD` (if generated migrations exist), `SENSITIVE_CONFIG_GLOBS`
- `E2E_FORBIDDEN_HOSTS` — the production hosts from the Test environments round (substrings that identify them)
- Turn on `TENANT_ISOLATION_CHECK`/`FRONTEND_ENV_CHECK`/`DESIGN_TOKEN_CHECK` only if the user opted in, with their supporting values.

## Step 5 — Finish

1. Run `grep -rnE '\{\{[A-Z][A-Z0-9_]*\}\}' .ai .claude CLAUDE.md | grep -vE 'CUSTOMIZATION.md|agents/harness-|workflows/harness-improvement|commands/init-project.md|standards/project/[a-z]+/(dotnet|node|react|angular)/|standards/universal/vcs/|examples/'` and resolve or report any leftover tokens. The exclusions are exactly the step 3 exclusions — reference-only trees and the files that document token names. It must return nothing.
2. Ask whether to delete the reference-only trees now that the stack is chosen — the unused per-stack
   folders under `.ai/standards/project/**/<stack>/`, the unused `.ai/standards/universal/vcs/*`
   profiles, and an `examples/` directory if this repo has one. Delete only what they confirm.
3. Append a one-line entry to `.ai/memory/decisions.md`: `YYYY-MM-DD | Initialized agent system for {{PROJECT_NAME}} from harness v<version> | via /init-project | initializer`, where `<version>` is the contents of `.claude/HARNESS_VERSION`. Leave that file as it is: it records which template release this project was set up from.
4. Summarize what was filled and suggest the first real command (e.g. `/ba <feature>` or `/agents:architect`).

Project description: $ARGUMENTS

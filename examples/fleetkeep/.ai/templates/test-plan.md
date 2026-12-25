<!-- Prepend the branded header from .ai/templates/artifact-header.md before this content. -->
# Test Plan: [Feature Name]

**Test ID prefix:** [PREFIX]

## Scope
[What is being tested]

## Coverage matrix
One row per acceptance criterion in `user-stories.md`.

| Criterion | Test cases |
|---|---|
| AC-1.1 | [PREFIX]-TC-001, [PREFIX]-TC-010 |
| AC-1.2 | none — [the tester's reason, in their words] |

## Test Cases
`Level` is one of `unit`, `integration`, `component`, `e2e`, `manual`.

### Happy Path
| ID | Level | Scenario | Input | Expected Result | Status |
|---|---|---|---|---|---|
| [PREFIX]-TC-001 | [level] | | | | |

### Edge Cases
| ID | Level | Scenario | Input | Expected Result | Status |
|---|---|---|---|---|---|
| [PREFIX]-TC-010 | [level] | | | | |

### Error Cases
| ID | Level | Scenario | Input | Expected Result | Status |
|---|---|---|---|---|---|
| [PREFIX]-TC-020 | [level] | | | | |

## Coverage Target
- Unit: 80% of business logic
- Integration: All API endpoints
- E2E: Critical user journeys

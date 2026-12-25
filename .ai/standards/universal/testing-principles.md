# Testing Principles (Universal)

## Philosophy

- **Test behavior, not implementation.** Good tests survive refactoring; they assert outcomes,
  not internal calls.
- **Arrange / Act / Assert** structure in every test.
- **One assertion concept per test.** Multiple `expect`s are fine if they verify one behavior.

## The FIRST properties

Tests must be **Fast, Isolated, Repeatable, Self-validating, Timely** (written with the code,
not bolted on later).

## Test pyramid

Many **unit** tests, fewer **integration** tests, few **e2e** tests. Push logic down to the
level where it's cheapest to test thoroughly.

## Mocking

- Mock **external** services (network, third-party APIs, clock/randomness when needed).
- **Don't mock your own code** you could exercise directly — prefer real collaborators or
  lightweight in-memory fakes (e.g. fake repositories) over heavy mocks.

## Naming

`"it should <expected behavior> when <condition>"`. The name describes the guarantee, not the
mechanics.

Where the feature's test spec gives its test cases prefixed ids (e.g. `INSP-TC-001`), a test that
implements one of those cases carries the case's id, written exactly as in the spec: in the test's
display name (`"INSP-TC-001 returns 409 when the record already exists"`), or in a comment
directly above the test where the framework's test names cannot hold a hyphen.

## Hygiene

- **Never skip flaky tests** — fix the flake or delete the test. A skipped test is a lie about
  coverage.
- No conditional logic or randomness that makes failures non-reproducible.
- Keep fixtures small and intention-revealing.

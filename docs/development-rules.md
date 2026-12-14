# PASL Development Rules

## 1. Strict Test-Driven Development (TDD)
- Nothing is implemented until automated tests exist.
- A task is complete only when its automated tests pass.
- A phase is complete only when:
    1. All tests for the current step pass.
    2. All tests from previous steps pass.
    3. Integration tests pass.
    4. End-to-end tests applicable to the phase pass.
    5. The complete regression suite passes.

## 2. Nested Development Model
Project -> Phase -> Step -> Requirement -> Test -> Implementation -> Validation.

## 3. Test Immutability
- Never modify an existing test to make an implementation pass.
- Tests may only be changed if requirements or architecture change.

## 4. No Big-Bang Implementation
- Implement only the current phase. Do not implement future phases early.

## 5. Architectural Philosophy
- Separation of concerns.
- Dependency inversion.
- Interface-driven design.
- Provider independence.
- Local-first processing.
- Privacy by default.

## 6. Mocking Policy
- Use mocks for external systems in unit tests.
- Use real implementations in integration tests.
- Use a deterministic `FakeLLMService` for LLM testing to avoid API dependency.

## 7. Test Environment Isolation
- Tests must use temporary directories (e.g., `tmp_path` in pytest).
- Never modify `~/.personal-ai/` during tests.

## 8. Failure Protocol
- If tests fail: STOP. Report failing test, expected vs actual, and cause. Fix implementation.
- If requirement is ambiguous: STOP and ask for clarification.

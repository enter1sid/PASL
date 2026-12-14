# PASL Contracts

## 1. LLM Service Contract
All LLM providers must implement the `LLMService` interface:
- `process_request(request: LLMRequest) -> LLMResponse`
- `get_capabilities() -> LLMCapabilities`
- `health_check() -> bool`

## 2. LLM Data Transfer Objects (DTOs)
- `LLMRequest`: `request_id`, `session_id`, `provider`, `model`, `messages`, `tools`, `metadata`.
- `LLMResponse`: `request_id`, `provider`, `model`, `content`, `usage`, `tool_calls`, `metadata`.

## 3. Memory Contract
The Memory system must provide:
- Retrieval based on semantic similarity, metadata, recency, and importance.
- Persistence to canonical storage (SQLite) and semantic index (LanceDB).
- Ability to rebuild the semantic index from canonical data.

## 4. Context Contract
The Context Engine must produce a `CompiledContext`:
- `user_profile`, `preferences`, `memories`, `projects`, `constraints`.

## 5. Event Contract
Events must be provider-independent and follow a standard format:
- `event_type`, `timestamp`, `payload`, `request_id` (optional).

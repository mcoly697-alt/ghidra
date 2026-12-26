# Architecture

KALLAMOULAH AI uses the modular-primitives approach described by the public
[OpenJarvis architecture overview](https://github.com/open-jarvis/OpenJarvis/blob/main/docs/architecture/overview.md)
and its
[core registries](https://github.com/open-jarvis/OpenJarvis/blob/main/src/openjarvis/core/registry.py).
This project is an independent implementation; it does not copy OpenJarvis or
Ghidra source files.

## Implemented prototype boundaries

| Boundary | Implementation | Current limitation |
| --- | --- | --- |
| Interface and API | `web/index.html`, `server.py` | Responsive browser UI; not a native Android client. |
| Orchestration / agent | `orchestrator.py` | One simple conversational flow; no autonomous planning loop. |
| Model provider | `models.py`, `registry.py` | One registered OpenAI-compatible remote provider; no local inference. |
| Memory | `memory.py` | Optional, bounded, process-local RAM only; off by default. |
| Tools | None enabled | No model-triggered tool execution, shell, or filesystem access. |
| Runtime / device capability | Not implemented | Does not claim local model feasibility based on RAM alone. |
| Transport | `server.py` | Standard-library HTTP server for development; production TLS must be external. |

The provider registry makes the model adapter replaceable without coupling the
conversation handler to a provider SDK. The next architecture increments should
add separately registered agent, inference-engine, tool, and memory backends,
with explicit capabilities and permission checks before any tool can run.

## Request flow

Browser or API client → request validation and optional bearer authentication →
assistant orchestration → provider adapter registry → configured remote model →
bounded optional memory update → JSON response.

No user message is written to logs. Conversation history is sent to the model
provider only when memory is enabled and a session is continued. Model/provider
credentials remain server-side.

# Roadmap

Status reflects code present in this repository, not a production-readiness
claim.

## Implemented prototype

- Modular Python service, model-provider boundary, basic orchestration, bounded
  optional process-local memory, HTTP JSON API, responsive browser interface.
- Input limits, loopback default, remote-bind token requirement, provider URL
  checks, bounded network retries, and automated unit/integration tests.

## Planned; not operational yet

- Add separate registered agent, inference-engine, memory, and tool backends
  following the OpenJarvis modular-primitives pattern.
- Define documented interfaces for model catalogs, capability detection, and
  permission-gated specialized tools.
- Native Android 12/13 client and device/network lifecycle testing.
- Device-specific local inference evaluation with measured RAM, CPU, accelerator,
  battery, thermal, and model-quantization constraints. No local model should be
  enabled solely because a device reports 8 GB RAM.
- Persistent, user-controlled encrypted memory with deletion and retention
  controls.
- User identity, per-user authorization, rate limiting, and managed secrets.
- Structured offline queue/retry behavior and explicit status for unsent input.
- API schema generation, deployment packaging, observability, and production
  threat modeling.

Production validation requires tests on the actual target hardware and a
deployment design that supplies TLS, identity, monitoring, and secret
management.

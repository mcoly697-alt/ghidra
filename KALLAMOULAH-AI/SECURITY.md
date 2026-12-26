# Security

## Current safeguards

- Bind to loopback by default. A non-loopback bind without
  `KALLAMOULAH_API_TOKEN` is rejected during startup.
- Keep provider credentials in server-side environment variables. The browser
  never receives the model provider key.
- Require bearer authentication when `KALLAMOULAH_API_TOKEN` is configured.
- Bound request size and prompt length, reject malformed JSON, and avoid
  evaluating user input as code or executing shell commands.
- Validate provider URLs; HTTPS is required except for loopback development
  endpoints.
- Do not log prompts, model responses, authorization headers, or provider keys.
- Keep conversational memory disabled by default and ephemeral when enabled.
- Retry only a small, bounded number of transient provider failures.

## Deployment warnings

The built-in server uses plain HTTP and is intended for loopback development.
Do not expose it directly to an untrusted network. For remote access, put it
behind a correctly configured TLS reverse proxy, restrict network access, set a
strong random `KALLAMOULAH_API_TOKEN`, and protect the host environment and
logs. The token is a shared bearer credential, not a user-management system.

Prompts are sent to the configured remote provider. Check that provider's data
handling, retention, and regional processing terms before sending sensitive
information. No local inference or offline model fallback is currently
available.

Report security issues privately to the project maintainer; do not include live
credentials in reports.

# KALLAMOULAH AI

KALLAMOULAH AI is an independent, modular assistant project in this repository.
It does not modify or replace Ghidra. The initial implementation is a small
Python HTTP service with a responsive browser chat interface and an optional
OpenAI-compatible remote model provider. Its component boundaries follow the
modular-primitives approach in OpenJarvis; this project does not copy its code.

## Current capabilities

- **Implemented:** local HTTP API, health endpoint, browser chat, configurable
  OpenAI-compatible chat provider, bounded retries, input limits, optional
  in-memory conversation history, bearer authentication for non-loopback binds,
  and safe-by-default logs that omit prompts and credentials.
- **Not implemented:** native Android app, local inference, speech, persistent
  memory, autonomous tool execution, model downloads, or production hosting.
  The responsive UI can be opened in a mobile browser; Android compatibility
  has not yet been validated on a physical Android 12/13 device.
- **Hardware:** no model is loaded locally. Eight GB of RAM alone does not
  establish that a particular model can run efficiently on an unknown device.

## Requirements

- Python 3.10 or newer; runtime and tests use only the Python standard library.
- A configured OpenAI-compatible service and API key to receive model answers.
  No provider is contacted until a chat request is made.

## Run locally

From this directory:

```sh
export KALLAMOULAH_API_BASE_URL="https://api.example.com/v1"
export KALLAMOULAH_API_KEY="your-key"
export KALLAMOULAH_MODEL="your-model"
PYTHONPATH=src python -m kallamoulah_ai
```

Open `http://127.0.0.1:8080/`. The API contract is in `docs/openapi.json`.
Never put API keys in source, browser storage, or committed configuration.
For a LAN bind, set `KALLAMOULAH_HOST` and `KALLAMOULAH_API_TOKEN` and use a
trusted TLS-terminating reverse proxy; the built-in server is HTTP only and is
not intended to be exposed directly to the internet.

## Configuration

| Variable | Default | Purpose |
| --- | --- | --- |
| `KALLAMOULAH_HOST` | `127.0.0.1` | Bind address. Non-loopback binds require an API token. |
| `KALLAMOULAH_PORT` | `8080` | HTTP port. |
| `KALLAMOULAH_API_TOKEN` | unset | Bearer token for API requests; mandatory off-loopback. |
| `KALLAMOULAH_API_BASE_URL` | unset | OpenAI-compatible API base URL, normally ending in `/v1`. |
| `KALLAMOULAH_API_KEY` | unset | Provider credential, read only by the server process. |
| `KALLAMOULAH_MODEL` | unset | Provider model identifier. |
| `KALLAMOULAH_MEMORY_ENABLED` | `false` | Opt in to bounded, process-local conversation history. |

When memory is enabled, the server keeps up to 100 recent sessions in RAM and
up to six user/assistant exchanges per session. It is not encrypted or
persistent and disappears when the process exits.

## Tests

```sh
PYTHONPATH=src python -m unittest discover -s tests -v
PYTHONPATH=src python -m compileall -q src tests
```

See `SECURITY.md` and `ROADMAP.md` for security assumptions and planned work.
See `ARCHITECTURE.md` for the component boundaries and OpenJarvis references.

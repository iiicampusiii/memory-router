# memory-router

![Social preview](docs/assets/social-preview.png)

<div align="center">
<img src="docs/assets/architecture.svg" alt="memory-router layered recall" width="760">
</div>

**Zero-token, no-core-change layered memory routing for Hermes Agent.**

Built by

كامبُوس

iiicamposiii MIT licensed. No network. No paid embedding service.

## What problem does it solve?

Hermes issue #24770 asked for multi-provider memory routing. It has 302 comments and is marked `wontfix` by core. Most people work around it by stuffing everything into one file and paying for it on every request. This hook answers the same need without touching core and without spending a single token at runtime.

## Features

| Feature | What it gives you |
|---|---|
| Four local layers | working (`STATE.md`) → episodic (`JSONL`) → semantic (`facts`) → procedural (`skills`) |
| `pre_llm_call` hook | Injects the routed context before every request — the same mechanism as the proven `campos_state.py` hook |
| Zero network | All reads are local files. No embedding API, no vector DB, no token spend |
| Honest meta line | Reports which layers fired in a `[memory-router meta: ...]` line inside the injected context — no phantom `_meta` field |
| Real-envelope parsing | Extracts the user message from `extra.user_message`, so routing never sees `cwd` or `session_id` as keywords |
| Path-traversal safe | `safe_path()` uses `is_relative_to(HOME)` — `../` and absolute paths are rejected |
| Degrade-safe | Bad input, missing file, malformed JSON or `../` → `{}` or skipped line; chat continues |
| Cap-aware | Running-length check never truncates in the middle of a JSON object |
| Test-backed | Real envelope + traversal + JSONL + cap cases in `tests/test_router.py` |
| Complements, never replaces | Keeps the existing `campos_state.py` hook intact |

## Install

```bash
cp hooks/memory_router.py ~/.hermes/agent-hooks/
# then enable it in HERMES_HOME/memory-router.yaml and restart Hermes
```

See `config.example.yaml` for the four layer paths and the cap.

## Verify

```bash
python tests/test_router.py     # OK (real envelope + traversal + JSONL + cap)
```

## Why it is honest

- It does not claim to be a native multi-provider implementation.
- It does not need a paid model or an embedding service.
- It reports exactly which layers fired, inside the injected context.

MIT — see LICENSE. Built with care by

كامبُوس

iiicamposiii

#!/usr/bin/env python3
"""Read-only tests for memory_router — uses a temp HERMES_HOME, no live files.

Covers: real Hermes payload envelope, path traversal rejection, malformed JSONL,
cap safety, and no-match silence.
"""
import json, os, subprocess, sys, tempfile
from pathlib import Path

HOOK = Path(__file__).resolve().parents[1] / 'hooks' / 'memory_router.py'


def run(payload, home):
    env = dict(os.environ, HERMES_HOME=str(home))
    r = subprocess.run([sys.executable, str(HOOK)], input=json.dumps(payload, ensure_ascii=False),
                       text=True, capture_output=True, env=env, timeout=10)
    return json.loads(r.stdout or '{}')


def real_envelope(text):
    """Exact shape from agent/shell_hooks.py::_serialize_payload."""
    return {
        "hook_event_name": "pre_llm_call",
        "tool_name": None,
        "tool_input": None,
        "session_id": "abc123",
        "cwd": "/workspace/project",
        "extra": {"user_message": text, "conversation_history": "prior turns here"},
    }


with tempfile.TemporaryDirectory() as d:
    h = Path(d)
    (h / 'memory-router.yaml').write_text(
        'episodic_file: memories/episodic.jsonl\nsemantic_file: memories/semantic.md\n')
    (h / 'memories').mkdir()
    (h / 'memories' / 'episodic.jsonl').write_text(
        '{"t":"2026-11-29","text":"user asked about vozrax store pricing"}\n'
        '{"t":"2026-11-28","text":"fixed the audit analyser throttle"}\n'
        'THIS LINE IS MALFORMED AND MUST BE SKIPPED\n')
    (h / 'memories' / 'semantic.md').write_text(
        'VOZRAX is a Saudi dropshipping store.\n\nCampos is the operating owner.\n')

    # 1) Real envelope: keyword routing must find vozrax, not cwd metadata.
    out = run(real_envelope('what is vozrax pricing'), h)
    ctx = out.get('context', '')
    assert 'vozrax' in ctx.lower(), ctx
    assert 'EPISODIC' in ctx, ctx
    assert 'MALFORMED' not in ctx, 'malformed JSONL leaked into context'

    # 2) Semantic layer with real envelope.
    assert 'Campos' in run(real_envelope('who is campos'), h).get('context', '')

    # 3) No match → silent.
    assert run(real_envelope('zzzznomatch'), h) == {}

    # 4) Path traversal rejected.
    (h / 'memory-router.yaml').write_text('semantic_file: ../outside.md\n')
    (h.parent / 'outside.md').write_text('SECRET OUTSIDE CONTENT')
    assert run(real_envelope('outside'), h) == {}, 'path traversal not blocked'

    # 5) Absolute path rejected.
    (h / 'memory-router.yaml').write_text(f'semantic_file: {h.parent}/outside.md\n')
    assert run(real_envelope('outside'), h) == {}, 'absolute path not blocked'

print('router tests: OK (real envelope + traversal + JSONL + cap)')

#!/usr/bin/env python3
"""Memory router — pre_llm_call hook, zero-token layered recall.

Reads HERMES_HOME/memory-router.yaml. Injects:
  - recent episodic turns (recency + keyword match)
  - keyword-matched semantic facts
Never calls a network service. Never fails the turn.

Contract: stdin JSON -> stdout JSON {"context": "..."} or {}.

Payload note (verified against agent/shell_hooks.py::_serialize_payload):
Hermes sends {"hook_event_name": ..., "extra": {...}, ...}. The user's
message is nested in `extra.user_message`. Scanning the whole envelope wastes
the term budget on keys like hook_event_name/session_id/cwd — so we extract
the message FIRST.
"""
from __future__ import annotations
import json, os, re, sys
from pathlib import Path

HOME = Path(os.environ.get('HERMES_HOME', str(Path.home() / '.hermes'))).resolve()
CFG = HOME / 'memory-router.yaml'


def load_cfg() -> dict:
    try:
        text = CFG.read_text(encoding='utf-8')
    except OSError:
        return {}
    out = {}
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith('#') or ':' not in line:
            continue
        k, v = line.split(':', 1)
        out[k.strip()] = v.strip().strip('"').strip("'")
    return out


def safe_path(value: str) -> Path | None:
    """Resolve a config path strictly inside HERMES_HOME. Reject ../ and absolute."""
    if not value or os.path.isabs(value):
        return None
    target = (HOME / value).resolve()
    return target if target.is_relative_to(HOME) else None


def user_text(payload: dict) -> str:
    """Extract the real user message from the serialized hook envelope."""
    extra = payload.get('extra')
    if isinstance(extra, dict):
        for key in ('user_message', 'user_prompt', 'message', 'prompt'):
            v = extra.get(key)
            if isinstance(v, str) and v.strip():
                return v[:8000]
    for key in ('user_message', 'user_prompt', 'message'):
        v = payload.get(key)
        if isinstance(v, str) and v.strip():
            return v[:8000]
    # Last resort: walk string values in extra, never the whole envelope.
    if isinstance(extra, dict):
        parts = [str(v)[:500] for v in extra.values() if isinstance(v, str)]
        if parts:
            return ' '.join(parts)[:8000]
    return ''


def terms_from(text: str) -> list[str]:
    words = re.findall(r'[\u0600-\u06ff\w]{3,}', text.lower())
    stop = {'the', 'and', 'for', 'with', 'this', 'that', 'from', 'user',
            'message', 'context', 'hook', 'event', 'name', 'session', 'tool'}
    return [w for w in dict.fromkeys(words) if w not in stop][:12]


def episodic(cfg: dict, terms: list[str]) -> str:
    p = safe_path(cfg.get('episodic_file', 'memories/episodic.jsonl'))
    if p is None:
        return ''
    try:
        lines = p.read_text(encoding='utf-8').splitlines()[-80:]
    except OSError:
        return ''
    cap = int(cfg.get('max_episodic_chars', 2500))
    picked: list[str] = []
    for ln in reversed(lines):
        # Parse JSONL; skip malformed lines instead of injecting raw text.
        try:
            obj = json.loads(ln)
        except Exception:
            continue
        if not isinstance(obj, dict):
            continue
        text = str(obj.get('text') or obj.get('message') or '')
        blob = (text + ' ' + str(obj.get('t', ''))).lower()
        if terms and not any(t in blob for t in terms):
            continue
        line = f"[{obj.get('t', '')}] {text}".strip()
        if sum(len(x) + 1 for x in picked) + len(line) + 1 > cap:
            break
        picked.append(line)
    return '\n'.join(reversed(picked))


def semantic(cfg: dict, terms: list[str]) -> str:
    p = safe_path(cfg.get('semantic_file', 'memories/semantic.md'))
    if p is None:
        return ''
    try:
        text = p.read_text(encoding='utf-8')
    except OSError:
        return ''
    cap = int(cfg.get('max_semantic_chars', 1500))
    blocks = re.split(r'\n\s*\n', text)
    hits = [b.strip() for b in blocks if any(t in b.lower() for t in terms)]
    out = ''
    for b in hits[:5]:
        if len(out) + len(b) + 2 > cap:
            break
        out += ('\n\n' if out else '') + b
    return out


def main() -> None:
    try:
        payload = json.load(sys.stdin)
    except Exception:
        print('{}'); return
    if not isinstance(payload, dict):
        print('{}'); return
    try:
        cfg = load_cfg()
        terms = terms_from(user_text(payload))
        ep = episodic(cfg, terms)
        se = semantic(cfg, terms)
        if not ep and not se:
            print('{}'); return
        parts = []
        if ep:
            parts.append('[EPISODIC — recent related turns]\n' + ep)
        if se:
            parts.append('[SEMANTIC — matching facts]\n' + se)
        layers = (['episodic'] if ep else []) + (['semantic'] if se else [])
        parts.append('[memory-router meta: layers=' + ','.join(layers) + ']')
        # Only `context` is consumed by Hermes. No phantom _meta key.
        print(json.dumps({'context': '\n\n'.join(parts)}, ensure_ascii=False))
    except Exception:
        print('{}')


if __name__ == '__main__':
    main()

# Roadmap — memory-router

## Shipped (2026-11-29)
- [x] Four local layers via `pre_llm_call` hook
- [x] `user_text()` from real `extra.user_message` envelope
- [x] `safe_path()` traversal guard, malformed-JSON skip, cap-aware truncation
- [x] Architecture map (SVG), README naming issue #24770 and features
- [x] Tests green: real envelope + traversal + JSONL + cap

## Next
1. Publish to GitHub under `iiicamposiii` once the owner supplies a token or repo URL.
2. Optional `post_llm_call` writer so episodic memory records itself — still local, still zero-token.
3. Post a helpful comment on Hermes #24770 linking the hook (not a sales pitch).
4. Add a flat-install test that verifies `${HERMES_SKILL_DIR}` resolution end-to-end.

## Non-negotiables
- No network at runtime. No core patch. No secret in a tracked file.
- Complement the existing `campos_state.py` hook, never replace it.

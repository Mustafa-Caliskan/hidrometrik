---
name: yokkota-team
description: Coordinate with Claude Code and Codex teammates via yokkota-team MCP (sync, debate decisions, update contracts, and handoff without copy-paste).
---

# YokKota Team Coordination Skill

Use the `yokkota-team` MCP server tools concisely to collaborate with teammates running Claude Code and Codex.

## Core Actions
1. **Session Start / Sync:** Call `register_agent` once per session (with `agent_id="antigravity"`), then use `sync_brief` to read deltas (you can pass `mention_of="antigravity"` to reduce noise). Never call MCP on every file edit.
2. **Debate & Decide:** When a shared architecture or API decision is needed, call `manage_decision(action="propose", ...)` and optionally `wait_for_updates(channel="debate", mention_of="antigravity", timeout_sec=20)` so Claude Code and Codex can respond directly without manual copy-paste. Decisions lock once 2 distinct agents approve (`required_approvals=2` default). If `wait_for_updates` drops due to Wi-Fi/host sleep, fall back once to `sync_brief` and continue.
3. **Shared Contracts:** Before editing `CONTRACTS.md` or shared schemas, call `manage_claim(action="claim", path=...)`. After updating, mirror the concise API/schema summary with `upsert_contract(...)` and release the claim.
4. **Handoff & Cross-Review:** When a feature or PR is ready, post a 3-4 line summary to `channel="review"` via `post_message` and release any active claims.

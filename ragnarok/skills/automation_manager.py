"""
ragnarok/skills/automation_manager.py
─────────────────────────────────────
Skill: automation_manager
Create, list, run, pause, resume, or delete 100% free local LLM automations.
"""

from __future__ import annotations

from typing import Any

from ragnarok.skills.registry import SkillManifest
from ragnarok.triggers.automations import get_automation_manager

MANIFEST = SkillManifest(
    name="automation_manager",
    description=(
        "Manage 100% free local LLM automations (scheduled daily/interval tasks, "
        "file-watch rules, or on-demand workflows powered by local Ollama at $0 cost)."
    ),
    risk_level="medium",
    required_permissions=[],
    parameters={
        "action": {
            "type": "string",
            "description": "'create_from_text', 'list', 'run', 'enable', 'disable', or 'delete'.",
            "enum": ["create_from_text", "list", "run", "enable", "disable", "delete"],
        },
        "instruction": {
            "type": "string",
            "description": "Natural-language automation instruction (for create_from_text).",
        },
        "rule_id": {
            "type": "string",
            "description": "Automation rule ID (for run, enable, disable, delete).",
        },
    },
    required=["action"],
)


def run(args: dict[str, Any]) -> str:
    action = str(args.get("action") or "list").lower().strip()
    mgr = get_automation_manager()

    if action == "create_from_text":
        instr = str(args.get("instruction") or "").strip()
        if not instr:
            return "Error: 'instruction' is required for create_from_text."
        rule = mgr.create_from_natural_language(instr)
        return (
            f"Created free local LLM automation [{rule['id']}]: {rule['name']} "
            f"(trigger={rule['trigger_type']} {rule['schedule_spec']}, cost=$0.00)"
        )

    if action == "list":
        rules = mgr.list_rules()
        if not rules:
            return "No automations configured yet."
        lines = [
            f"- [{r['id']}] {r['name']} | {r['trigger_type']} ({r['schedule_spec'] or 'on-demand'}) "
            f"| enabled={r['enabled']} | runs={r['run_count']} | $0.00"
            for r in rules
        ]
        return "Local LLM Automations ($0/month):\n" + "\n".join(lines)

    rule_id = str(args.get("rule_id") or "").strip()
    if not rule_id:
        return f"Error: 'rule_id' is required for action '{action}'."

    if action == "run":
        res = mgr.run_rule(rule_id)
        return f"Automation [{rule_id}] {res['status']} in {res['latency_ms']}ms ($0.00):\n{res['output']}"
    if action == "enable":
        rule = mgr.set_enabled(rule_id, True)
        return f"Automation [{rule_id}] enabled." if rule else f"Rule '{rule_id}' not found."
    if action == "disable":
        rule = mgr.set_enabled(rule_id, False)
        return f"Automation [{rule_id}] paused." if rule else f"Rule '{rule_id}' not found."
    if action == "delete":
        ok = mgr.delete_rule(rule_id)
        return f"Automation [{rule_id}] deleted." if ok else f"Rule '{rule_id}' not found."

    return f"Error: Unknown automation_manager action '{action}'."

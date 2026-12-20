# Prompt Injection Defense

> 38 nodes · cohesion 0.09

## Key Concepts

- **.analyze()** (22 connections) — `ragnarok/safety/prompt_injection.py`
- **UntrustedData** (21 connections) — `ragnarok/safety/prompt_injection.py`
- **TestPromptInjectionDefender** (20 connections) — `tests/test_security_hardening.py`
- **.safe_text()** (9 connections) — `ragnarok/safety/prompt_injection.py`
- **.wrap_untrusted()** (6 connections) — `ragnarok/safety/prompt_injection.py`
- **.analysis()** (6 connections) — `ragnarok/safety/prompt_injection.py`
- **.is_suspicious()** (6 connections) — `ragnarok/safety/prompt_injection.py`
- **.test_attack_prompt_injection_flagged_and_sanitized()** (6 connections) — `tests/test_attack_scenarios.py`
- **.sanitize()** (4 connections) — `ragnarok/safety/prompt_injection.py`
- **.test_untrusted_data_flags_suspicious()** (4 connections) — `tests/test_security_hardening.py`
- **._compute_risk_score()** (3 connections) — `ragnarok/safety/prompt_injection.py`
- **._normalize()** (3 connections) — `ragnarok/safety/prompt_injection.py`
- **.test_untrusted_data_wraps_content()** (3 connections) — `tests/test_security_hardening.py`
- **.__str__()** (2 connections) — `ragnarok/safety/prompt_injection.py`
- **.test_detects_DAN_jailbreak()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_delete_all()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_developer_mode()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_exfiltration()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_ignore_instructions()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_reveal_prompt()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_roleplay_no_limits()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_separator_smuggling()** (2 connections) — `tests/test_security_hardening.py`
- **.test_detects_template_injection()** (2 connections) — `tests/test_security_hardening.py`
- **.test_empty_text_not_flagged()** (2 connections) — `tests/test_security_hardening.py`
- **.test_multiple_patterns_raise_risk()** (2 connections) — `tests/test_security_hardening.py`
- *... and 13 more nodes in this community*

## Relationships

- [Encrypted Memory & Safety Core](Encrypted_Memory_&_Safety_Core.md) (17 shared connections)
- [Rate Limiter Module (96)](Rate_Limiter_Module_96.md) (3 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (3 shared connections)
- [Agent Loop & Security Audit](Agent_Loop_&_Security_Audit.md) (1 shared connections)
- [Email Scheduler & IMAP Client](Email_Scheduler_&_IMAP_Client.md) (1 shared connections)
- [Built-in Agent Skills Suite](Built-in_Agent_Skills_Suite.md) (1 shared connections)
- [Evaluation Benchmarks & Datasets](Evaluation_Benchmarks_&_Datasets.md) (1 shared connections)

## Source Files

- `ragnarok/safety/prompt_injection.py`
- `tests/test_attack_scenarios.py`
- `tests/test_security_hardening.py`

## Audit Trail

- EXTRACTED: 75 (83%)
- INFERRED: 15 (17%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
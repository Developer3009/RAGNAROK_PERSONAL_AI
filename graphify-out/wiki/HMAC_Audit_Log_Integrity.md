# HMAC Audit Log Integrity

> 23 nodes · cohesion 0.13

## Key Concepts

- **AuditSigner** (12 connections) — `ragnarok/safety/audit_integrity.py`
- **TestAuditSigner** (9 connections) — `tests/test_security_hardening.py`
- **._make_signer()** (7 connections) — `tests/test_security_hardening.py`
- **.verify_line()** (5 connections) — `ragnarok/safety/audit_integrity.py`
- **._compute_hmac()** (4 connections) — `ragnarok/safety/audit_integrity.py`
- **.sign_entry()** (4 connections) — `ragnarok/safety/audit_integrity.py`
- **.verify_log_file()** (4 connections) — `ragnarok/safety/audit_integrity.py`
- **.test_different_keys_fail_verification()** (4 connections) — `tests/test_security_hardening.py`
- **_derive_signing_key()** (3 connections) — `ragnarok/safety/audit_integrity.py`
- **get_audit_signer()** (3 connections) — `ragnarok/safety/audit_integrity.py`
- **.__init__()** (2 connections) — `ragnarok/safety/audit_integrity.py`
- **.test_detects_tampered_entry()** (2 connections) — `tests/test_security_hardening.py`
- **.test_sign_produces_jsonl()** (2 connections) — `tests/test_security_hardening.py`
- **.test_verify_line_missing_hmac()** (2 connections) — `tests/test_security_hardening.py`
- **.test_verify_malformed_json()** (2 connections) — `tests/test_security_hardening.py`
- **.test_verify_valid_entry()** (2 connections) — `tests/test_security_hardening.py`
- **Path** (1 connections)
- **Verify all entries in a JSONL audit log file. Returns: {"total": N, "valid": M,…** (1 connections) — `ragnarok/safety/audit_integrity.py`
- **Derive a 32-byte signing key from the Fernet encryption key + fixed salt. Falls…** (1 connections) — `ragnarok/safety/audit_integrity.py`
- **Signs and verifies JSONL audit log entries using HMAC-SHA256. Thread-safe…** (1 connections) — `ragnarok/safety/audit_integrity.py`
- **Compute HMAC-SHA256 of the payload string.** (1 connections) — `ragnarok/safety/audit_integrity.py`
- **Serialise `entry` to a compact JSON string, compute HMAC, and return a single…** (1 connections) — `ragnarok/safety/audit_integrity.py`
- **Verify the HMAC in a JSONL log line. Returns: (True, "ok") if the entry is…** (1 connections) — `ragnarok/safety/audit_integrity.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (5 shared connections)
- [FastAPI Web Dashboard Core](FastAPI_Web_Dashboard_Core.md) (1 shared connections)

## Source Files

- `ragnarok/safety/audit_integrity.py`
- `tests/test_security_hardening.py`

## Audit Trail

- EXTRACTED: 37 (92%)
- INFERRED: 3 (8%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
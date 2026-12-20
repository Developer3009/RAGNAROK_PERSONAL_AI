# Hardware-Bound Secret Vault

> 21 nodes · cohesion 0.13

## Key Concepts

- **MerkleAuditLog** (19 connections) — `ragnarok/safety/vault.py`
- **audit_with_merkle()** (6 connections) — `ragnarok/safety/vault.py`
- **.test_entry_count_persists()** (6 connections) — `tests/test_innovations.py`
- **verify_audit_integrity()** (5 connections) — `ragnarok/safety/vault.py`
- **get_merkle_log()** (4 connections) — `ragnarok/safety/vault.py`
- **.get_root_hash()** (4 connections) — `ragnarok/safety/vault.py`
- **TestAuditWithMerkle** (4 connections) — `tests/test_innovations.py`
- **.test_verify_audit_integrity()** (4 connections) — `tests/test_innovations.py`
- **.entry_count()** (3 connections) — `ragnarok/safety/vault.py`
- **.__init__()** (3 connections) — `ragnarok/safety/vault.py`
- **._load_state()** (3 connections) — `ragnarok/safety/vault.py`
- **.test_audit_with_merkle_returns_hash()** (3 connections) — `tests/test_innovations.py`
- **.__init__()** (2 connections) — `ragnarok/safety/vault.py`
- **Path** (2 connections)
- **.test_genesis_state()** (2 connections) — `tests/test_innovations.py`
- **An append-only, cryptographically-chained audit log. The hash chain ensures: -…** (1 connections) — `ragnarok/safety/vault.py`
- **Read the last hash and entry count from existing log.** (1 connections) — `ragnarok/safety/vault.py`
- **Return the current root hash (integrity fingerprint of entire log).** (1 connections) — `ragnarok/safety/vault.py`
- **Log an audit event to the Merkle-chained log. Returns the entry hash for the…** (1 connections) — `ragnarok/safety/vault.py`
- **Verify the complete audit log chain integrity. Call from health checks.** (1 connections) — `ragnarok/safety/vault.py`
- **Entry count should load correctly from existing log file.** (1 connections) — `tests/test_innovations.py`

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (9 shared connections)
- [Merkle Chain Audit Trail](Merkle_Chain_Audit_Trail.md) (8 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (2 shared connections)
- [Vault Module (74)](Vault_Module_74.md) (1 shared connections)

## Source Files

- `ragnarok/safety/vault.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 41 (85%)
- INFERRED: 7 (15%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
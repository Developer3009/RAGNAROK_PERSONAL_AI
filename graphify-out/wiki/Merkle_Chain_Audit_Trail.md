# Merkle Chain Audit Trail

> 19 nodes · cohesion 0.16

## Key Concepts

- **TestMerkleAuditLog** (12 connections) — `tests/test_innovations.py`
- **.append()** (11 connections) — `ragnarok/safety/vault.py`
- **MerkleAuditEntry** (7 connections) — `ragnarok/safety/vault.py`
- **.compute_hash()** (6 connections) — `ragnarok/safety/vault.py`
- **.verify_chain()** (6 connections) — `ragnarok/safety/vault.py`
- **.test_verify_chain_detects_tampering()** (5 connections) — `tests/test_innovations.py`
- **.merkle_log()** (3 connections) — `tests/test_innovations.py`
- **.test_hash_determinism()** (3 connections) — `tests/test_innovations.py`
- **.test_verify_chain_valid()** (3 connections) — `tests/test_innovations.py`
- **.to_jsonl_record()** (2 connections) — `ragnarok/safety/vault.py`
- **.test_append_creates_entry()** (2 connections) — `tests/test_innovations.py`
- **.test_different_inputs_different_hashes()** (2 connections) — `tests/test_innovations.py`
- **.test_hash_chain_linkage()** (2 connections) — `tests/test_innovations.py`
- **A single audit log entry in the Merkle chain. entry_hash = SHA256(event +…** (1 connections) — `ragnarok/safety/vault.py`
- **Compute the SHA-256 Merkle hash for this entry.** (1 connections) — `ragnarok/safety/vault.py`
- **Append a new entry to the Merkle audit chain.** (1 connections) — `ragnarok/safety/vault.py`
- **Verify the integrity of the entire audit chain. Returns: {valid: bool, entries:…** (1 connections) — `ragnarok/safety/vault.py`
- **Modifying a log entry should fail chain verification.** (1 connections) — `tests/test_innovations.py`
- **Same inputs must always produce the same hash.** (1 connections) — `tests/test_innovations.py`

## Relationships

- [Hardware-Bound Secret Vault](Hardware-Bound_Secret_Vault.md) (8 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (3 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (2 shared connections)
- [Temporal Knowledge Graph (Yggdrasil)](Temporal_Knowledge_Graph_Yggdrasil.md) (1 shared connections)

## Source Files

- `ragnarok/safety/vault.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 30 (71%)
- INFERRED: 12 (29%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
# Vault Module (74)

> 30 nodes · cohesion 0.13

## Key Concepts

- **HardwareBoundVault** (19 connections) — `ragnarok/safety/vault.py`
- **TestHardwareBoundVault** (13 connections) — `tests/test_innovations.py`
- **.set()** (10 connections) — `ragnarok/safety/vault.py`
- **.get()** (8 connections) — `ragnarok/safety/vault.py`
- **._get_fernet()** (6 connections) — `ragnarok/safety/vault.py`
- **._load_secrets()** (6 connections) — `ragnarok/safety/vault.py`
- **.get()** (6 connections) — `ragnarok/safety/vault.py`
- **.verify_hardware_binding()** (5 connections) — `ragnarok/safety/vault.py`
- **.delete()** (4 connections) — `ragnarok/safety/vault.py`
- **._derive_master_key()** (4 connections) — `ragnarok/safety/vault.py`
- **._save_secrets()** (4 connections) — `ragnarok/safety/vault.py`
- **.test_vault_delete_key()** (4 connections) — `tests/test_innovations.py`
- **.list_keys()** (3 connections) — `ragnarok/safety/vault.py`
- **.test_vault_list_keys()** (3 connections) — `tests/test_innovations.py`
- **.test_vault_multiple_secrets_isolated()** (3 connections) — `tests/test_innovations.py`
- **.test_vault_secrets_encrypted_at_rest()** (3 connections) — `tests/test_innovations.py`
- **.test_vault_set_and_get()** (3 connections) — `tests/test_innovations.py`
- **.test_vault_update_secret()** (3 connections) — `tests/test_innovations.py`
- **.vault()** (3 connections) — `tests/test_innovations.py`
- **get_vault()** (2 connections) — `ragnarok/safety/vault.py`
- **.test_hardware_fingerprint_is_stable()** (2 connections) — `tests/test_innovations.py`
- **.test_vault_get_missing_returns_default()** (2 connections) — `tests/test_innovations.py`
- **.test_vault_verify_hardware_binding()** (2 connections) — `tests/test_innovations.py`
- **Encrypted secret vault whose master key is bound to the current machine's…** (1 connections) — `ragnarok/safety/vault.py`
- **Derive a 32-byte master key from hardware fingerprint. Scrypt KDF with hardware…** (1 connections) — `ragnarok/safety/vault.py`
- *... and 5 more nodes in this community*

## Relationships

- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (7 shared connections)
- [Vault Module (169)](Vault_Module_169.md) (4 shared connections)
- [Test E2E 3Runs Module (166)](Test_E2E_3Runs_Module_166.md) (2 shared connections)
- [Hardware-Bound Secret Vault](Hardware-Bound_Secret_Vault.md) (1 shared connections)
- [Temporal Knowledge Graph (Yggdrasil)](Temporal_Knowledge_Graph_Yggdrasil.md) (1 shared connections)

## Source Files

- `ragnarok/safety/vault.py`
- `tests/test_innovations.py`

## Audit Trail

- EXTRACTED: 54 (77%)
- INFERRED: 16 (23%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
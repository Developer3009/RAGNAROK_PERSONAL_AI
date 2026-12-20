# Vault Module (169)

> 9 nodes · cohesion 0.25

## Key Concepts

- **._load_or_create_fernet()** (7 connections) — `ragnarok/safety/vault.py`
- **WindowsDPAPI** (4 connections) — `ragnarok/safety/vault.py`
- **.decrypt()** (3 connections) — `ragnarok/safety/vault.py`
- **.encrypt()** (3 connections) — `ragnarok/safety/vault.py`
- **Fernet** (2 connections)
- **Windows Data Protection API (DPAPI) wrapper. DPAPI encrypts data so that only…** (1 connections) — `ragnarok/safety/vault.py`
- **Encrypt bytes using DPAPI. Windows-only.** (1 connections) — `ragnarok/safety/vault.py`
- **Decrypt DPAPI-encrypted bytes. Windows-only.** (1 connections) — `ragnarok/safety/vault.py`
- **Load hardware-bound Fernet key or create a new one.** (1 connections) — `ragnarok/safety/vault.py`

## Relationships

- [Vault Module (74)](Vault_Module_74.md) (4 shared connections)
- [Core Agent & Council Utilities](Core_Agent_&_Council_Utilities.md) (1 shared connections)

## Source Files

- `ragnarok/safety/vault.py`

## Audit Trail

- EXTRACTED: 14 (100%)
- INFERRED: 0 (0%)
- AMBIGUOUS: 0 (0%)

---

*Part of the graphify knowledge wiki. See [index](index.md) to navigate.*
# Database Design (ERD)

Versi: 1.0 | Fase: 1 (analisis, tanpa coding) | Status: rancangan, menunggu persetujuan

## 1. Daftar Tabel (§8)

`users`, `devices`, `device_tokens`, `pairing_codes`, `projects`, `agent_types`, `agent_sessions`, `agent_events`, `terminal_logs`, `remote_commands`, `command_results`, `approval_requests`, `audit_logs`, `idempotency_keys`, `notifications`.

Redis dipakai untuk: cache, queue, rate limit, lock (session command lock), nonce bridge (disesuaikan: Redis dipakai persis seperti §8 "bridge_nonces (atau Redis)").

## 2. ERD (Mermaid)

```mermaid
erDiagram
    users ||--o{ devices : owns
    users ||--o{ projects : owns
    users ||--o{ audit_logs : performs
    devices ||--o{ device_tokens : has
    devices ||--o{ pairing_codes : generates
    devices ||--o{ projects : hosts
    devices ||--o{ agent_sessions : runs
    projects ||--o{ agent_sessions : contains
    agent_types ||--o{ agent_sessions : types
    agent_sessions ||--o{ agent_events : produces
    agent_sessions ||--o{ terminal_logs : emits
    agent_sessions ||--o{ remote_commands : receives
    remote_commands ||--o| command_results : yields
    agent_sessions ||--o{ approval_requests : raises
    remote_commands }o--o| approval_requests : targets
    devices ||--o{ audit_logs : subject

    users {
        uuid id PK
        string name
        string email UK
        string password_hash
        timestamp created_at
        timestamp updated_at
    }

    devices {
        uuid id PK
        uuid user_id FK
        string name
        string os
        string bridge_version
        boolean is_online
        timestamp last_heartbeat_at
        timestamp created_at
        timestamp revoked_at
    }

    device_tokens {
        uuid id PK
        uuid device_id FK
        string token_hash UK
        timestamp issued_at
        timestamp expires_at
        timestamp revoked_at
    }

    pairing_codes {
        uuid id PK
        uuid user_id FK
        uuid device_id FK
        string code_hash UK
        smallint attempts
        timestamp expires_at
        timestamp used_at
    }

    projects {
        uuid id PK
        uuid user_id FK
        uuid device_id FK
        string name
        string local_path
        string language
        string repo_url
        timestamp last_activity_at
        timestamp created_at
    }

    agent_types {
        uuid id PK
        string slug UK
        string name
        string adapter_class
        string version_required
        json capabilities
        timestamp created_at
    }

    agent_sessions {
        uuid id PK
        uuid user_id FK
        uuid device_id FK
        uuid project_id FK
        uuid agent_type_id FK
        int pid
        string status
        timestamp started_at
        timestamp ended_at
        smallint exit_code
        timestamp last_activity_at
        text error
    }

    agent_events {
        uuid event_id PK
        uuid session_id FK
        uuid device_id FK
        bigint sequence
        string type
        timestamp occurred_at
        json payload
    }

    terminal_logs {
        uuid id PK
        uuid session_id FK
        bigint sequence
        string stream
        json payload
        timestamp occurred_at
    }

    remote_commands {
        uuid id PK
        uuid session_id FK
        string type
        string status
        json payload
        uuid idempotency_key
        int ttl_seconds
        timestamp created_at
        timestamp dispatched_at
        timestamp executing_at
        timestamp completed_at
    }

    command_results {
        uuid id PK
        uuid command_id FK
        boolean success
        text output
        smallint exit_code
        timestamp completed_at
        uuid idempotency_key UK
    }

    approval_requests {
        uuid id PK
        uuid session_id FK
        string description
        string status
        timestamp created_at
        timestamp resolved_at
    }

    audit_logs {
        uuid id PK
        uuid user_id FK
        uuid device_id FK
        string action
        json context
        string request_id
        timestamp created_at
    }

    idempotency_keys {
        uuid id PK
        string key_hash UK
        string scope
        uuid resource_id
        timestamp expires_at
    }

    notifications {
        uuid id PK
        uuid user_id FK
        string type
        json payload
        timestamp read_at
        timestamp created_at
    }
```

## 3. Index (dengan alasan dan rencana verifikasi)

| Tabel | Index | Alasan query nyata | Verifikasi |
|---|---|---|---|
| agent_events | UNIQUE (session_id, sequence) | mencegah duplikasi + deteksi celah sequence | EXPLAIN saat Fase 4/10 |
| agent_events | (device_id, occurred_at) | query aktivitas device di dashboard | EXPLAIN |
| agent_events | (session_id, occurred_at) | cursor pagination event per session | EXPLAIN |
| terminal_logs | (session_id, sequence) | cursor pagination output terminal | EXPLAIN |
| remote_commands | (session_id, status) | ambil antrian FIFO per session | EXPLAIN |
| remote_commands | (status, expires_at) | job expiry command | EXPLAIN |
| remote_commands | UNIQUE (idempotency_key) | idempotency command | EXPLAIN |
| devices | (user_id, is_online) | dashboard list device online status | EXPLAIN |
| devices | (status, expires_at) pada view device_tokens | revoke/rotation | EXPLAIN |
| audit_logs | (user_id, created_at) | audit trail per pengguna | EXPLAIN |
| pairing_codes | (code_hash) | lookup pairing | EXPLAIN |
| agent_sessions | (user_id, status) | dashboard session aktif | EXPLAIN |
| agent_sessions | (device_id, status) | ambil session per device untuk bridge | EXPLAIN |

**Catatan SQLite:** SQLite mendukung `UNIQUE(a,b)` (composite unique index) sejak lama - sama seperti MySQL. Verifikasi: migration + `PRAGMA index_list` di Fase 4.

## 4. Strategi Tabel Besar

- `agent_events` dan `terminal_logs` tumbuh cepat. Strategi:
  1. Retention job (Fase 12): hapus event/log lebih tua dari N hari (default 30 saat development, dikonfigurasi via `.env` `RETENTION_DAYS`).
  2. Kompresi payload: payload > 1 KiB disimpan terkompresi? — **Tidak** untuk prototype (kompresi menambah kompleksitas tanpa data nyata yang membuktikan kebutuhan). Payload dibatasi 32 KiB (ADR-012).
  3. Partisi: tidak untuk prototype (MySQL partisi butuh tuning berbasis data nyata). Ditandai sebagai fase pengembangan di Fase 17 Performance.
- Backup: `mysqldump` harian (Fase 19) + uji restore.

## 5. Relasi dan Cascade

- `users -> devices`: restrict delete (device harus di-revoke dulu).
- `devices -> agent_sessions`: cascade delete? **Tidak** — restrict; session adalah data historis. Soft delete perangkat, data session tetap.
- `agent_sessions -> agent_events / terminal_logs / remote_commands`: cascade delete saat session dihapus (data operasional, bukan historis audit).
- `remote_commands -> command_results`: cascade delete.
- Transaction untuk operasi penting: pairing, command dispatch, event batch insert.

## 6. UUID untuk Identifier Publik

Semua PK memakai UUID (§8) - `uuid` field di MySQL 8 mendukung `BINARY(16)` atau `CHAR(36)`. Prototype: `CHAR(36)` + Laravel `$casts = ['id' => 'uuid']` (mudah dibaca, sangat baik untuk debugging). Optimasi biner ditunda sampai ada data nyata (Fase 17).

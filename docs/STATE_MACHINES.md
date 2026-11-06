# State Machine, Flowchart, dan Sequence Diagram

Versi: 1.0 | Fase: 1 (analisis, tanpa coding) | Status: rancangan, menunggu persetujuan

## 1. State Machine: Session (§7 + ADR-006)

Status: `idle`, `starting`, `running`, `waiting_input`, `waiting_approval`, `completed`, `failed`, `stopped`, `unknown`.

`disconnected` **bukan** status session (ADR-006); penanda turunan dari `devices.is_online`.

```mermaid
stateDiagram-v2
    [*] --> idle: POST /sessions (dashboard)
    idle --> starting: bridge ambil session start
    starting --> running: adapter start() OK
    starting --> failed: adapter start() error
    running --> waiting_input: adapter event resmi
    waiting_input --> running: input diterima
    running --> waiting_approval: adapter event resmi
    waiting_approval --> running: approve/reject diterima
    running --> completed: adapter selesai (exit 0)
    running --> failed: adapter error (exit != 0)
    running --> stopped: stop_session (user)
    waiting_input --> stopped: stop_session (user)
    waiting_approval --> stopped: stop_session (user)
    running --> unknown: adapter tidak dapat menentukan
    waiting_input --> unknown: adapter tidak dapat menentukan
    waiting_approval --> unknown: adapter tidak dapat menentukan
    unknown --> running: adapter kembali dapat menentukan
    completed --> [*]
    failed --> [*]
    stopped --> [*]
```

Aturan:
- Terminal: `completed`, `failed`, `stopped`. Tidak ada transisi keluar dari status terminal.
- Setiap transisi mencatat pemicu dan siapa yang berhak (server atau bridge) di `agent_events` (tipe `session.status_changed`).
- Status non-terminal + `devices.is_online=false` → dashboard menampilkan badge "Bridge offline" (ADR-006).

## 2. State Machine: Command (§7 + ADR-008)

```mermaid
stateDiagram-v2
    [*] --> pending: POST /sessions/{id}/commands
    pending --> dispatched: GET /bridge/commands (server)
    dispatched --> executing: POST ack (bridge)
    executing --> succeeded: POST result (bridge)
    executing --> failed: POST result (bridge)
    executing --> failed: execution timeout (bridge/server)
    pending --> expired: TTL lewat (job server)
    dispatched --> expired: TTL lewat (job server)
    pending --> cancelled: POST cancel (user)
    dispatched --> cancelled: POST cancel (user)
    executing --> interrupted: command interrupt (user, via interrupt)
    succeeded --> [*]
    failed --> [*]
    expired --> [*]
    cancelled --> [*]
    interrupted --> [*]
```

Aturan:
- Terminal: `succeeded`, `failed`, `expired`, `cancelled`, `interrupted`.
- `cancel` pada `executing` = 409; gunakan command `interrupt` (bila adapter mendukung).
- Idempotency: `Idempotency-Key` pada POST command; ack/result memakai command_id.

## 3. Flowchart: Monitoring Agent (dashboard ↔ bridge ↔ CLI)

```mermaid
flowchart TD
    A[Dashboard dibuka] --> B{Login?}
    B -- tidak --> C[Halaman login]
    B -- ya --> D[Dashboard]
    D --> E[Load device list + session list API]
    E --> F[Connect Reverb private channels]
    F --> G{Tunggu event}
    G -- event terminal_output --> H[Append terminal view, update sequence cursor]
    G -- event session.status_changed --> I[Update badge status]
    G -- event command.status_changed --> J[Update command card]
    G -- device offline scheduler --> K[Badge device: offline]
    K --> G
    H --> G
    I --> G
    J --> G
    G -- deteksi celah sequence --> L[GET /events?from_sequence=N, replay lokal]
    L --> G
```

## 4. Sequence: Remote Instruction (dashboard ke CLI)

```mermaid
sequenceDiagram
    participant U as Dashboard (browser)
    participant L as Laravel API
    participant R as Redis (queue/lock)
    participant B as Agent Bridge
    participant C as CLI (adapter)

    U->>L: POST /sessions/{id}/commands (type=send_instruction, Idempotency-Key)
    L->>L: validasi + cek kepemilikan + cek FIFO lock
    L->>R: simpan command (status=pending)
    L-->>U: 202 Accepted + command_id

    B->>L: GET /bridge/commands (long-poll)
    L->>R: ambil FIFO per session (priority: interrupt/stop)
    L-->>B: command (status=dispatched)

    B->>L: POST /bridge/commands/{id}/ack
    L->>R: lock session:{id}:command-exec (TTL 30s)
    L-->>B: 200 OK (status=executing)

    B->>C: adapter.write_input(instruction)
    C-->>B: stdout/stderr chunks
    B->>L: POST /bridge/events (batch terminal_output, sequence)
    L->>L: simpan + broadcast ke Reverb
    L-->>U: WebSocket push (terminal view update)

    C-->>B: selesai / hasil
    B->>L: POST /bridge/commands/{id}/result
    L->>R: lepas lock
    L-->>U: WebSocket push (command.status_changed)
```

## 5. Sequence: Pairing (perangkat baru)

```mermaid
sequenceDiagram
    participant U as Dashboard
    participant L as Laravel
    participant B as Agent Bridge (baru)

    U->>L: POST /devices/pairing-codes
    L-->>U: code (ditampilkan sekali, TTL 10 menit)
    U-->>B: pengguna memasukkan code di host bridge
    B->>L: POST /devices/pair (code + device_info)
    L->>L: verifikasi hash code + attempts + TTL
    L-->>B: 201 + token (ditampilkan sekali, hash disimpan)
    B->>B: simpan token di SQLite lokal (dilindungi izin berkas)
    L-->>U: WebSocket push (device paired)
```

## 6. Sequence: Heartbeat dan Deteksi Offline

```mermaid
sequenceDiagram
    participant B as Agent Bridge
    participant L as Laravel + Scheduler
    participant U as Dashboard

    loop setiap interval (default 15 detik)
        B->>L: POST /bridge/heartbeat
        L->>L: update devices.last_heartbeat_at + is_online=true
    end

    loop setiap 1 menit (scheduler)
        L->>L: cari device dengan last_heartbeat_at > 3 x interval
        L->>L: set is_online=false
        L-->>U: WebSocket push (device offline)
    end
```

## 7. Sequence: Reconnect dan Sinkronisasi Event Tertunda

```mermaid
sequenceDiagram
    participant B as Agent Bridge
    participant L as Laravel
    participant U as Dashboard

    Note over B: koneksi hilang; antrian lokal SQLite menampung event
    B->>B: exponential backoff + jitter
    B->>L: POST /bridge/events (batch + last_sequence)
    L->>L: simpan; cek sequence gap vs server
    alt ada celah
        L-->>B: 409 + expected_sequence
        B->>L: POST /bridge/events (replay dari antrian lokal)
    end
    L-->>U: WebSocket push (event tertunda)
```

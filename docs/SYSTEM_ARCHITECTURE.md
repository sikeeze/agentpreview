# Arsitektur Sistem

Versi: 1.0 | Fase: 1 (analisis, tanpa coding) | Status: rancangan, menunggu persetujuan

## 1. Gambaran Umum

Tiga komponen (sesuai §5):

```
[Pengguna: Browser desktop/ponsel]
        │  HTTPS  ( Laravel Sanctum / Reverb WebSocket )
        ▼
┌──────────────────────────────────────────────┐
│  A. Web Application (Laravel 13.40)          │
│  - Auth, pairing, project, session           │
│  - Event pipeline, command queue, dashboard  │
│  - MySQL 8 (data) + Redis (cache/queue/lock) │
│  - Reverb (WebSocket server, terpisah)       │
└──────────────────────────────────────────────┘
        ▲  HTTPS outbound-only (push events, long-poll commands)
        │
┌───────┴──────────────────────────────────────┐
│  B. Agent Bridge (Python 3.14, Windows)      │
│  - heartbeat, event collector, SQLite lokal  │
│  - process manager + PTY (ConPTY/pywinpty)   │
│  - command dispatcher, redaction, security   │
└──────────────────────────────────────────────┘
        │  subprocess + PTY
        ▼
┌──────────────────────────────────────────────┐
│  C. AI Coding Agent CLI                      │
│  - Hermes / OpenCode / Claude Code           │
└──────────────────────────────────────────────┘
```

## 2. Komponen A: Web Application (Laravel)

**Stack terverifikasi 2026-11-04:** Laravel Framework 13.40.0, PHP 8.5.10, Breeze 2.4.2 (Blade + Tailwind + Alpine), Pest 5.0.1, Pint 1.32.1, Sanctum (untuk API), Vite 8.

Tanggung jawab:
- Autentikasi pengguna (Sanctum session + token API).
- Manajemen perangkat (pairing, revoke, rotate).
- Manajemen project (metadata; **bukan** filesystem).
- Penyimpanan event, log terminal, command + hasil.
- Queue command (FIFO per session, Redis lock) + TTL expiration.
- Scheduler: deteksi offline (≤3× heartbeat), retention, command expiry.
- Real-time: broadcast event ke dashboard via Reverb.
- Audit log (terpisah dari terminal output).

**Alur data utama:**
1. Bridge push event batch → `POST /bridge/events` (idempotent via event_id) → simpan ke MySQL → dispatch job → broadcast ke channel Reverb `private-session.{uuid}`.
2. Dashboard kirim command → `POST /sessions/{id}/commands` → validasi + simpan `pending` → bridge ambil via `GET /bridge/commands` (long-poll) → ack → eksekusi → result → broadcast.

## 3. Komponen B: Agent Bridge (Python)

**Stack terverifikasi 2026-11-04:** Python 3.14.7, pywinpty 3.1.2 (ConPTY), httpx 0.28.1 / aiohttp 3.14.5.

Struktur folder (§5.2):
```
agent-bridge/
├── app/
│   ├── core/            # config, logging (correlation_id), lifecycle
│   ├── adapters/        # hermes.py, opencode.py, claude_code.py, base.py
│   ├── process_manager/ # spawn, PTY, exit handling
│   ├── terminal/        # output chunking, ANSI, redaction
│   ├── communication/   # HTTP client (outbound), heartbeat, long-poll
│   ├── event_collector/ # batching, sequence, queue lokal (SQLite)
│   ├── command_dispatcher/ # ack, execute, result report
│   ├── security/        # HMAC signing, nonce, allowlist root
│   └── storage/         # SQLite lokal (queue + state)
├── config/
├── tests/
├── main.py
└── requirements.txt
```

## 4. Komponen C: Adapter CLI

Interface adapter (§5.3) - `abc.ABC`, snake_case:
`validate_configuration()`, `detect_version()`, `capabilities()`, `start()`, `write_input()`, `send_approval()`, `interrupt()`, `stop()`, `get_status()`, `collect_output()`.

Fungsi yang tidak didukung CLI mengembalikan `UnsupportedOperation` (bukan gagal diam-diam). Status yang tidak bisa ditentukan secara resmi → `unknown`. `waiting_input`/`waiting_approval` tidak boleh ditebak dari kecocokan teks output saja (gunakan event resmi bila tersedia; lihat CLI_CAPABILITY_MATRIX.md untuk ketersediaan per CLI).

## 5. Deployment (development)

Docker Compose (Fase 3):
- `mysql:8` volume persisten, port 3306
- `redis:7` port 6379
- `reverb` (PHPServer less) port 8080 (WS)
- Laravel via `php artisan serve` (development) — php-fpm + nginx di deployment final (Fase 19)

Bridge berjalan di komputer pengguna (Windows) sebagai proses biasa (development) / Windows Service (Fase 19).

## 6. Observability

- `correlation_id` dari dashboard → Laravel → Bridge → adapter (§16). Setiap log JSON terstruktur memuatnya.
- Metrik: latensi command, latensi event, retry, antrian lokal, error rate (Fase 17).
- Health check: `GET /health`, `GET /health/ready` (Fase 5).

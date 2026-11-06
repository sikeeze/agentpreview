# Agent Bridge - Rancangan Modul

Versi: 1.0 | Fase: 2 (desain detail, tanpa coding) | Status: rancangan, menunggu persetujuan
Stack: Python 3.14.7, asyncio, pywinpty 3.1.2 (ConPTY), httpx 0.28.1, SQLite lokal.

## 1. Struktur Modul (§5.2)

```
agent-bridge/
├── app/
│   ├── core/            # config, logging, lifecycle, exceptions
│   ├── adapters/        # base.py, hermes.py, opencode.py, claude_code.py
│   ├── process_manager/ # spawn, PTY, exit handling, watchdog
│   ├── terminal/        # output chunking, ANSI, decode, redaction
│   ├── communication/   # HTTP client (outbound), heartbeat, long-poll, HMAC
│   ├── event_collector/ # batching, sequence, queue lokal
│   ├── command_dispatcher/ # ack, execute, result report
│   ├── security/        # HMAC signing, nonce, allowlist root, token storage
│   ├── storage/         # SQLite (queue + state)
│   └── observability/   # metrics, correlation_id propagation
├── config/
├── tests/
├── main.py
└── requirements.txt
```

## 2. core

Tanggung jawab:
- `config.py`: memuat `.env` bridge (server URL, device token storage path, heartbeat interval, queue limit, redaction toggle).
- `logging.py`: log JSON terstruktur ke stderr dan file rotasi; setiap baris memuat `correlation_id`, `device_id`, `session_id` (bila ada).
- `lifecycle.py`: graceful shutdown (SIGINT/SIGTERM), stop session aktif, flush antrian lokal sebelum keluar.
- `exceptions.py`: `UnsupportedOperation`, `BridgeConfigError`, `AdapterError`, `QueueFullError`.

## 3. adapters

`BaseAdapter(abc.ABC)` dengan method: `validate_configuration()`, `detect_version()`, `capabilities()`, `start()`, `write_input()`, `send_approval()`, `interrupt()`, `stop()`, `get_status()`, `collect_output()`. Detail per CLI: CLI_INTEGRATION.md.

`capabilities()` mengembalikan dataclass flags. Method yang tidak didukung mengembalikan `UnsupportedOperation`.

## 4. process_manager

Tanggung jawab:
- `spawn(adapter, project_path)`: jalankan subprocess dengan PTY (pywinpty ConPTY).
- `read_loop`: baca output PTY async, kirim ke `terminal` module.
- `watchdog`: bila tidak ada output > N detik dan subprocess jalan, tidak melakukan apa-apa (bukan timeout - CLI bisa saja berpikir lama).
- `interrupt()`: CTRL_C_EVENT ke process group (ConPTY); tunggu 3 detik; kill bila masih hidup.
- `stop()`: kill subprocess; catat exit code.
- `resize(rows, cols)`: resize PTY.

## 5. terminal

Tanggung jawab:
- `decode(raw: bytes) -> str`: UTF-8 dengan `errors='replace'` (U+FFFD).
- `chunk(text: str) -> list[str]`: pecah output menjadi chunk ≤ 32 KiB (ADR-012).
- `redact(text: str) -> str`: ganti pola secret dengan `REDACTED-<hash8>` (ADR-010).
- `debounce`: kumpulkan output selama window pendek (mis. 50 ms) sebelum chunk, untuk mengurangi event rate (backpressure).
- Buffer memori dibatasi (mis. 256 KiB per session); bila melampaui, buang chunk tertua dan catat `output.truncated`.

## 6. communication

Tanggung jawab:
- `HmacSigner`: sign canonical request (method, path, timestamp, nonce, body sha256) dengan device secret.
- `HttpClient`: httpx async client dengan keep-alive, timeout, retry exponential backoff + jitter.
- `heartbeat_loop`: POST /bridge/heartbeat setiap interval (default 15 detik, dari config).
- `command_poll_loop`: GET /bridge/commands dengan `X-Long-Poll: 30` (ADR-011); bila ada command, kirim ke command_dispatcher; langsung mulai poll baru.
- `event_pusher`: ambil batch dari event_collector, POST /bridge/events; bila 409 (sequence gap), replay dari antrian lokal.

## 7. event_collector

Tanggung jawab:
- `append(event)`: tambah event ke antrian memori + SQLite (persisten).
- `sequence`: monotonik per session, diincrement dari state lokal (bukan dari server).
- `batch()`: kumpulkan batch ≤ 500 event atau ≤ 2 MiB.
- `mark_sent(event_ids)`: hapus dari antrian setelah server menerima (201).
- Bounded: bila antrian > limit (default 10.000 event), buang event `terminal_output` tertua (pertahankan event kritis: status, command result) + catat `output.truncated`.

## 8. command_dispatcher

Tanggung jawab:
- `handle(command)`: ack (POST ack) → dapat lock session → eksekusi via adapter → result (POST result).
- Validasi: command expired → tolak (409 dari server; bridge tidak mengeksekusi).
- `interrupt`/`stop_session` = priority: selalu di-dequeue lebih dulu (ADR-005).
- Eksekusi command `send_input`/`send_instruction` → `adapter.write_input(text)`.
- Eksekusi `approve`/`reject` → `adapter.send_approval(id, approved)`; bila `UnsupportedOperation` → result failed dengan alasan jelas.

## 9. security

Tanggung jawab:
- `token_store`: simpan device token di file dengan izin ketat (Windows ACL: hanya user).
- `nonce_client`: nonce acak per request; cache nonce di memori untuk deteksi duplikasi sisi client (defense in depth).
- `path_guard`: validasi project path di allowlist root (realpath, tolak `..`, tolak symlink keluar).
- `input_guard`: batas ukuran dan karakter instruksi sebelum dikirim ke adapter.

## 10. storage

SQLite lokal (`bridge.db`):
- `local_events`: event belum terkirim (id, session_id, sequence, type, payload, created_at).
- `session_state`: session_id, adapter, pid, status, last_sequence.
- `command_state`: command_id, status, started_at (untuk pemulihan setelah crash).
- WAL mode untuk konkurensi baca/tulis.

## 11. observability

- `correlation_id`: dibuat per command (UUID v4); diteruskan ke adapter sebagai bagian dari log; dikirim ke server di event payload metadata.
- Metrik lokal: latensi command, jumlah retry, ukuran antrian, error rate; diekspos via heartbeat `stats` (lihat openapi.yaml /bridge/heartbeat).

## 12. Pemulihan Setelah Restart (§6-I)

1. Bridge start → muat `session_state` dari SQLite.
2. Untuk session dengan status non-terminal: cek apakah subprocess CLI masih hidup (pid); bila ya, lampirkan kembali (reattach) bila memungkinkan; bila tidak, tandakan status `unknown` dan kirim event `session.status_changed`.
3. Antrian lokal event yang belum terkirim di-flush ulang ke server (dengan deteksi sequence gap).
4. Heartbeat segera dikirim untuk menandai device online.

## 13. main.py

```python
async def main():
    config = load_config()
    setup_logging(config)
    store = Storage(config.db_path)
    signer = HmacSigner(config.device_secret)
    http = HttpClient(config.server_url, signer)
    collector = EventCollector(store, config.queue_limit)
    dispatcher = CommandDispatcher(http, store)
    bridge = Bridge(config, http, collector, dispatcher, store)
    await bridge.run()  # heartbeat_loop + command_poll_loop + event_pusher
```

`Bridge.run()` menjalankan task asyncio: heartbeat, command poll, event push, signal handling.

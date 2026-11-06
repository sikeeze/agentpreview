# Desain REST API

Versi: 1.0 | Fase: 1 (analisis, tanpa coding) | Status: rancangan, menunggu persetujuan
Prefix: `/api/v1/`. Format error baku: `{ "error": { "code", "message", "details", "request_id" } }`.

Daftar endpoint sesuai §9. Detail contoh request/response akan ditulis di `docs/API_DOCUMENTATION.md` + `docs/openapi.yaml` pada **Fase 5** (setelah desain ini disetujui). Di Fase 1 ini, daftar endpoint + otorisasi + validasi inti ditampilkan untuk memastikan konsistensi dengan ERD dan state machine.

## 1. Auth (modul A)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| POST | `/auth/login` | publik | email, password; rate limit 5/menit/IP + 10/menit/akun |
| POST | `/auth/logout` | user | - |
| GET | `/auth/me` | user | - |

## 2. Devices (modul B)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| POST | `/devices/pair` | user | pairing_code (string), device_name, os, bridge_version; code TTL 10 menit; max 5 percobaan |
| GET | `/devices` | user | kepemilikan; cursor pagination |
| GET | `/devices/{device}` | user (owner) | - |
| DELETE | `/devices/{device}` | user (owner) | revoke + hapus token; konfirmasi eksplisit |
| POST | `/devices/{device}/revoke` | user (owner) | konfirmasi eksplisit |
| POST | `/devices/{device}/rotate-token` | user (owner) | token baru ditampilkan sekali |
| POST | `/devices/pairing-codes` | user | generates code; ditampilkan sekali; TTL 10 menit |

## 2.1 `/devices/pair` response content

- `device_id`, `token` (plain, ditampilkan sekali), `token_expires_at`.
- Error: 410 (code expired), 429 (too many attempts), 404 (code not found), 422 (validation).

## 3. Projects (modul C)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| GET | `/projects` | user | kepemilikan; cursor pagination |
| POST | `/projects` | user | name, device_id (owner), local_path, language?, repo_url? |
| GET | `/projects/{project}` | user (owner) | - |
| PUT | `/projects/{project}` | user (owner) | same as POST |
| DELETE | `/projects/{project}` | user (owner) | restrict bila ada session aktif |

## 4. Agents (modul D)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| GET | `/agents` | user | daftar agent_types + capabilities |
| GET | `/agents/{agent}` | user | detail agent_type |

## 5. Sessions (modul E)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| GET | `/sessions` | user | filter: device_id, project_id, status; cursor pagination |
| POST | `/sessions` | user | device_id (owner), project_id (owner), agent_type_id; status `starting` |
| GET | `/sessions/{session}` | user (owner) | - |
| POST | `/sessions/{session}/stop` | user (owner) | konfirmasi eksplisit; mengirim command `stop_session` |
| GET | `/sessions/{session}/logs` | user (owner) | cursor pagination; filter stream (stdout/stderr) |
| GET | `/sessions/{session}/events` | user (owner) | cursor pagination; filter type, from_sequence |

## 6. Commands (modul G)

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| POST | `/sessions/{session}/commands` | user (owner) | type ∈ {send_input, send_instruction, approve, reject, interrupt, stop_session}; payload type-specific; Idempotency-Key wajib |
| GET | `/commands/{command}` | user (owner) | - |
| POST | `/commands/{command}/cancel` | user (owner) | hanya `pending`/`dispatched`; `executing` → 409 (gunakan interrupt) |

## 7. Bridge (modul B/F/G/I) - HMAC auth, scope `/bridge/*`

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| POST | `/bridge/heartbeat` | bridge (HMAC) | device_id wajib; heartbeat: bridge_version, os, stats |
| POST | `/bridge/events` (batch) | bridge (HMAC) | event_id unique + sequence gap detection; body ≤ 2 MiB |
| GET | `/bridge/commands` | bridge (HMAC) | long-poll header `X-Long-Poll` (default 30s, max 60s) |
| POST | `/bridge/commands/{command}/ack` | bridge (HMAC) | command_id wajib |
| POST | `/bridge/commands/{command}/result` | bridge (HMAC) | result payload; command_id wajib |

## 8. Real-time (ADR-004)

| Channel | Isi | Otorisasi |
|---|---|---|
| `private-session.{uuid}` | event session (terminal output, status change, command status) | user owner session |
| `private-device.{uuid}` | status device, heartbeat | user owner device |
| `presence-session.{uuid}` | tab aktif (ADR-007) | user owner session |

## 9. Operasional

| Method | Endpoint | Otorisasi | Validasi inti |
|---|---|---|---|
| GET | `/health` | publik | liveness |
| GET | `/health/ready` | publik | koneksi DB + Redis + Reverb |

## 10. Standar Lain

- Pagination: cursor (`?cursor=...`, `per_page` default 20, max 100).
- `ETag` untuk resource jarang berubah (GET device, agent Types).
- Header: `Idempotency-Key`, `X-Request-Id`, rate limit headers standar.
- Body limit: 2 MiB (khususnya `/bridge/events`).
- Versioning: prefix `/api/v1/`; breaking change = versi baru.
- Mode respons ringkas dan ukuran halaman kecil untuk mobile (default `per_page=20`).
- Semua operasi tulis aman di-retry (idempotent).

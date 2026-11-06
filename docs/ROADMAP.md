# Roadmap Implementasi (20 Fase)

Versi: 1.0 | Fase: 1 | Tanggal: 2026-11-04 | Status: rancangan, menunggu persetujuan

Pemetaan 20 fase ke 7 milestone INSTRUKSIAGENT.md §15. Branch: `phase-NN` dari `dev`, merge ke `dev` setelah laporan + persetujuan.

## Pemetaan Milestone

| Milestone | Fase |
|---|---|
| M1 Analisis dan Desain | 1, 2 |
| M2 Fondasi Backend | 3, 4, 5, 6 |
| M3 Agent Bridge Inti | 7, 8, 9 |
| M4 Monitoring | 10, 11, 12 |
| M5 Remote Control | 13, 14, 15 |
| M6 Keamanan dan Optimalisasi | 16, 17 |
| M7 Evaluasi dan Finalisasi | 18, 19, 20 |

## Rincian Fase

### Fase 1 — Analisis kebutuhan & matriks CLI (M1, tanpa coding)
Dokumen: REQUIREMENTS.md, CLI_CAPABILITY_MATRIX.md, DECISIONS.md (ADR-001..004), SYSTEM_ARCHITECTURE.md, DATABASE_DESIGN.md, API_DESIGN.md, STATE_MACHINES.md, THREAT_MODEL.md, ROADMAP.md.
Selesai: dokumen disetujui pemilik proyek.

### Fase 2 — Desain detail (M1, tanpa coding)
ERD final + EXPLAIN rencana, openapi.yaml rancangan, desain adapter interface detail, desain Bridge modul per folder, SECURITY.md lengkap, risiko teknis.
Selesai: dokumen disetujui.

### Fase 3 — Infra fondasi (M2)
docker-compose.yml (mysql, redis, reverb), .env lengkap, koneksi terverifikasi, Pint + Pest baseline hijau, composer audit.

### Fase 4 — Database (M2)
Migration 15 tabel (UUID, FK, index), model + factory + seeder, cursor pagination trait, EXPLAIN dokumentasi.

### Fase 5 — API auth & standar (M2)
Sanctum, format error baku, X-Request-Id, Idempotency-Key, rate limit per endpoint, ETag, health endpoint, OpenAPI disinkronkan.

### Fase 6 — Devices & pairing (M2)
Pairing code (TTL 10 menit, sekali pakai, brute-force limit), token ditampilkan sekali, hash + scope /bridge/*, revoke/rotate, audit log.
Target: pairing end-to-end berjalan + test lulus.

### Fase 7 — Agent Bridge inti bagian 1 (M3)
agent-bridge/ Python: config, log JSON correlation_id, SQLite antrian lokal, koneksi keluar (HTTPS), auth HMAC, heartbeat, long-poll command, batching event, pytest.

### Fase 8 — Agent Bridge inti bagian 2 (M3)
Process manager, PTY Windows (ConPTY pywinpty), chunking output, sequence per chunk, backpressure, batas buffer, output.truncated.

### Fase 9 — Adapter (M3)
Interface abc + adapter Hermes + OpenCode, UnsupportedOperation, waiting_input/waiting_approval hanya dari event resmi.
Target: bridge menjalankan Hermes nyata dan melaporkan event.

### Fase 10 — Event pipeline (M4)
POST /bridge/events batch, idempotency event_id, deteksi celah sequence, redaction bridge+server, penyimpanan, API logs/events cursor.

### Fase 11 — Dashboard monitoring (M4)
Daftar device/session/project, detail session, terminal virtual scroll mobile 320px, real-time Reverb, indikator koneksi, jump to latest, tombol salin.

### Fase 12 — Koneksi & pemulihan (M4)
Scheduler deteksi offline ≤3× heartbeat, reconnect exponential backoff+jitter, sinkronisasi event tertunda, antrian lokal bounded. Offline ≠ proses berhenti.

### Fase 13 — Command lifecycle (M5)
pending→dispatched→executing→succeeded/failed/expired/cancelled/interrupted, TTL, idempotency, lock per session (Redis), FIFO queue, priority interrupt/stop.

### Fase 14 — Remote control UI (M5)
send_input/send_instruction/approve/reject/interrupt/stop_session, konfirmasi eksplisit (approve & stop), draf tersimpan saat putus, resume berbasis sequence.

### Fase 15 — Integrasi end-to-end (M5)
Pairing → start session Hermes nyata → pantau → input → approval → stop. Hasil pengujian nyata dicatat.

### Fase 16 — Hardening keamanan (M6)
Replay protection (nonce + clock skew), CORS ketat, CSP/HSTS/header, path traversal allowlist realpath di bridge, redaction pola secret, uji: lintas pengguna, token invalid, replay, injection.

### Fase 17 — Optimasi (M6)
Config/route cache, batch insert, eager loading anti-N+1, cache agregasi + invalidasi, gzip/brotli, Lighthouse mobile/desktop, dokumentasi before/after dengan angka nyata.

### Fase 18 — Pengujian menyeluruh (M7)
Feature, security, beban k6 (p50/p95/p99), mobile 320-1024px, chaos ringan, traceability matrix kebutuhan→modul→kasus uji, data uji direproduksi.

### Fase 19 — Operasional (M7)
Bridge sebagai Windows Service, queue worker + scheduler terkelola, backup + uji restore, CI GitHub Actions (pint, pest, composer audit, pytest, ruff), troubleshooting.

### Fase 20 — Finalisasi (M7)
Semua dokumen docs/ final, CHANGELOG, DEVELOPMENT_PROGRESS, instrumen UAT, panduan demo, merge dev→main, tag versi.

## Estimasi

Angka estimasi = perkiraan kasar untuk perencanaan, bukan jaminan. Tingkat kepercayaan: rendah (belum ada data historis).

| Fase | Estimasi | Catatan |
|---|---|---|
| 1-2 | 1-2 hari | dokumen |
| 3-6 | 1-2 minggu | fondasi backend |
| 7-9 | 2-3 minggu | bridge = paling sulit (PTY, async) |
| 10-12 | 1-2 minggu | event + dashboard |
| 13-15 | 1-2 minggu | remote control |
| 16-17 | 1-2 minggu | hardening + optimasi |
| 18-20 | 1-2 minggu | pengujian + finalisasi |

Total perkiraan: 8-14 minggu (paruh waktu) atau 4-7 minggu (penuh).

## Risiko Teknis (dirinci di Fase 2)

1. Approval terprogram CLI: UNVERIFIED untuk ketiga CLI (lihat CLI_CAPABILITY_MATRIX.md). Mitigasi: fallback `unknown` + tidak menebak teks output.
2. pywinpty + ConPTY di Python 3.14: pywinpty 3.1.2 terinstal; integrasi async perlu diuji (Fase 8).
3. Reverb + MySQL + Redis di Docker Desktop: backend Docker perlu dijalankan manual di mesin ini (diverifikasi 2026-11-04).
4. Hermes/OpenCode session resume: terverifikasi dasar (lihat ADR-1), namun session berdurasi panjang berpotensi drift.

## Definition of Done per Fase

1. Laporan format §16 (ringkasan, file berubah, ADR baru, hasil uji nyata, UNVERIFIED tersisa, risiko, pertanyaan).
2. `composer test` (Pest) dan `vendor/bin/pint --dirty --format agent` hijau (untuk fase yang mengubah PHP).
3. `pytest` + `ruff check` hijau (untuk fase yang mengubah Python).
4. Persetujuan eksplisit pemilik proyek sebelum merge ke dev.

# Keputusan Arsitektur (ADR)

Tanggal format ISO 8601. Setiap ADR: Konteks, Opsi, Keputusan, Konsekuensi.
Kode, tabel, endpoint: Bahasa Inggris. Narasi: Bahasa Indonesia.

---

## ADR-001: Prioritas adapter CLI = Hermes Agent + OpenCode (Daripada Claude Code/Codex)

- **Status:** Diterima (prakondisi, diverifikasi 2026-11-04)
- **Konteks:** INSTRUKSIAGENT.md §5.3 menyarankan adapter untuk Claude Code, Codex CLI, dan OpenCode CLI. Pemilik proyek meminta prioritas Hermes + OpenCode. Codex CLI tidak terpasang.
- **Bukti terverifikasi (2026-11-04, eksekusi langsung):**

| CLI | Versi | Terpasang | Bukti |
|---|---|---|---|
| Hermes Agent | 0.21.5+2702.gc3e45c9 | Ya | `hermes --version`; `hermes chat -q "..." --oneshot --format stream-json` memancarkan JSONL `{system init, text, result}`; `--resume <session_id>` terbukti melanjutkan konteks sesi (uji: sesi mengingat pertanyaan sebelumnya) |
| OpenCode | 1.19.3 | Ya | `opencode --version`; `opencode run --format json` memancarkan JSONL `{type: step_start\|text\|step_finish, sessionID, part}` dengan token usage dan cost |
| Claude Code | 2.1.310 | Ya | `claude --version`; `claude -p --output-format stream-json --verbose` memancarkan JSONL tipe `system/init`, `assistant`, `result`. Saat pengujian kredensial **belum ter-login** (`Not logged in · Please run /login`), sehingga fitur interaktif/approval tidak bisa diuji |
| Codex CLI | - | **Tidak** | Binary tidak ditemukan di PATH maupun AppData npm (`which codex` gagal) |

- **Keputusan:** Adapter prioritas: **Hermes** (utama) dan **OpenCode**. Adapter Claude Code tetap dibangun (CLI terpasang) tetapi pengetesan fitur interaktif/approval ditunda hingga kredensial tersedia. Codex CLI didukung via implementasi adapter berdasarkan dokumentasi, namun seluruh kapabilitasnya bertanda `UNVERIFIED` sampai ada CLI yang terpasang dan dapat diuji.
- **Konsekuensi:**
  - Matriks kapabilitas §5.4 dibuat untuk Hermes + OpenCode (terverifikasi) + Claude Code (sebagian) + Codex (UNVERIFIED).
  - Persiapan proses PTY sama untuk semua CLI (ConPTY via pywinpty 3.1.2 di Windows).
  - Jika Codex CLI dipasang nanti, matriks diverifikasi ulang.
  - Kapabilitas approval interaktif Hermes/OpenCode belum dibuktikan (UNVERIFIED) - butuh pengujian di Milestone 3.

## ADR-002: Database Utama = MySQL 8 (Docker), SQLite untuk Pengujian Otomatis

- **Status:** Diterima (prakondisi, diverifikasi 2026-11-04)
- **Konteks:** §4 mensyaratkan MySQL; MySQL tidak terpasang; Docker Desktop 29.6.2 tersedia (backend perlu dijalankan manual; WSL2 Ubuntu tersedia).
- **Opsi:** (1) MySQL di Docker Compose sesuai instruksi; (2) SQLite saja (nol konfigurasi, tapi melanggar §4); (3) MySQL native Windows (instalasi manual, port 3306).
- **Keputusan:** MySQL di Docker Compose (container `mysql`, volume persisten, port 3306). SQLite **hanya** untuk pengujian otomatis PHPUnit/Pest (in-memory/file) karena standar Laravel mendukungnya tanpa server - bukan substitusi MySQL.
- **Konsekuensi:** `docker-compose.yml` di Fase 3; `.env` `DB_CONNECTION=mysql`; koneksi diverifikasi dengan `php artisan migrate` sebelum lanjut.

## ADR-003: Redis via Docker Compose (cache, queue, lock, rate limit)

- **Status:** Diterima (prakondisi, 2026-11-04)
- **Konteks:** §4 mensyaratkan Redis untuk cache/queue/lock/rate-limit; Redis tidak terpasang.
- **Keputusan:** Redis di Docker Compose (container `redis`, port 6379). `QUEUE_CONNECTION=redis`, `CACHE_STORE=redis`, `SESSION_DRIVER=redis` dalam `.env` development.
- **Konsekuensi:** Butuh Redis aktif untuk menjalankan aplikasi development (start docker-compose). Queue worker dan scheduler dijalankan via `php artisan queue:work` + `php artisan schedule:run` (Supervisor/systemd di deployment final).

## ADR-004: Transport Real-Time = Laravel Reverb (WebSocket)

- **Status:** Diterima (prakondisi, 2026-11-04)
- **Konteks:** §5.5 mewajibkan ADR transport dashboard. Bridge sudah pasti outbound-only HTTPS (push events + poll commands) - transport ini hanya untuk dashboard ke Laravel.
- **Opsi yang dianalisis:**

| Opsi | Latensi | Kompleksitas | Firewall/NAT | Beban Server | Dampak Mobile |
|---|---|---|---|---|---|
| Long-polling | ~ interval poll | Rendah | OK | Tinggi (koneksi baru terus) | Boros baterai + data |
| SSE | ~ detik | Rendah (1 proses) | OK (outbound) | Rendah | Efisien, tapi 1 arah |
| WebSocket (Reverb) | ~ real-time | Sedang (server tambahan) | OK (outbound) | Rendah | Efisien, 2 arah |

- **Keputusan:** Laravel Reverb (WebSocket). Alasan: latensi real-time, 2 arah, efisien di mobile, didukung Laravel 13 secara native. SSE ditolak karena dashboard perlu mengirim state ke server; long-polling ditolak karena boros baterai mobile.
- **Konsekuensi:** Container Reverb di docker-compose; frontend memakai Laravel Echo; private channel per `session_id`/`device_id` dengan otorisasi channel. Event dibroadcast dari job setelah event batch disimpan (Fase 10).

## ADR-005: Konkurensi Command = FIFO Queue + Redis Lock per Session

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §5.6 menyatakan satu session hanya menerima satu command `executing` pada satu waktu; yang lain mengantre FIFO atau ditolak.
- **Opsi:** (1) Tolak saat ada yang sedang `executing` (error 409); (2) FIFO queue per session.
- **Keputusan:** **FIFO queue** per session. Alasan: UX dashboard lebih baik (pengguna tidak harus menunggu feedback error saat mengirim instruksi cepat beruntun); bridge mengambil command satu per satu.
- **Konsekuensi:** Redis lock `session:{id}:command-exec` dimiliki bridge saat `executing`. Jika bridge crash, lock TTL 30 detik dilepas otomatis. `interrupt` dan `stop_session` **selalu diutamakan** (di-dequeue lebih dulu) - kategori `priority` vs `normal`.

## ADR-006: Status `disconnected` = Penanda Turunan, Bukan Status Session

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §7 menyatakan status non-terminal menjadi `disconnected` bila heartbeat hilang, dan "putuskan via ADR apakah disconnected berupa status atau penanda turunan".
- **Keputusan:** `disconnected` adalah **penanda turunan** (flag/komposit), bukan nilai enum status session. Status session tetap (`idle, starting, running, waiting_input, waiting_approval, completed, failed, stopped, unknown`); `devices.is_online` + `devices.last_heartbeat_at` menjadi sumber penanda.
- **Alasan:**
  1. Host CLI (proses anak) bisa terus berjalan saat bridge kehilangan koneksi - `offline tidak sama dengan proses agent berhenti` (§6-I) tetap berlaku: status proses nyata hanya bridge yang tahu.
  2. Mencegah status conflict saat reconnect: bridge melaporkan status nyata, kita tidak perlu "mengembalikan" enum.
  3. Tabel state machine tetap rapi (§16 cek diri: status konsisten lintas dokumen).
- **Tampilan dashboard:** badge gabungan: `running` + device offline = "Running (Bridge offline)". Jika status session terminal dan bridge offline, tampilkan status terminal.
- **Konsekuensi:** Field `agent_sessions.status` tidak mengandung `disconnected`. Field `devices.is_online` + `devices.last_heartbeat_at` menjadi sumber penanda. `unknown` tetap ada sebagai status saat adapter tidak dapat menentukan.

## ADR-007: Identifikasi Tab Aktif (Pengirim Aktif) = Lease Redis 30 Detik + Heartbeat Broadcast

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §5.6 "Banyak tab boleh memantau; pengirim aktif diatur secara transparan".
- **Keputusan:** Tab browser memperoleh lease 30 detik via SSE/Websocket heartbeat ke channel `presence-session.{id}` (Reverb presence channel). Lease yang kedaluwarsa dianggap pasif. Tab yang aktif = pengirim input; tab lain melihat status "Anda memantau - tab lain sedang aktif".
- **Konsekuensi:** Reverb presence channel memberi daftar pengguna online; server memvalidasi lease saat POST command: jika lease dimiliki tab lain, response 409 dengan info pemilik. Event command gateway bridge tetap melalui polling bridge - tidak tergantung lease.

## ADR-008: State Machine Command (sesuai §7) + Idempotency

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §7 menyediakan kerangka state machine command. ADR ini memastikan konsistensi dengan API, ERD, dan sequence diagram.
- **Keputusan:** Tabel state machine command:
  - `pending -> dispatched` - server, saat Bridge mengambil (GET /bridge/commands)
  - `dispatched -> executing` - Bridge, saat ack (POST /bridge/commands/{id}/ack)
  - `executing -> succeeded | failed` - Bridge, saat hasil (POST /bridge/commands/{id}/result)
  - `executing -> failed` - Bridge/server, bila melewati execution timeout (alasan `timeout`)
  - `pending | dispatched -> expired` - server, TTL lewat (job)
  - `pending | dispatched -> cancelled` - pengguna (POST /commands/{id}/cancel)
  - `cancel` pada `executing`: hanya lewat command `interrupt` (bila adapter mendukung)
- **Konsekuensi:** Index `(session_id, status)` dan `(session_id, sequence)` untuk query ambil-antrian. Idempotency: `Idempotency-Key` pada POST command; ack/result memakai command_id (replay hasil idempoten).

## ADR-009: Event Output ANSI = Dipertahankan (Terminal View), Bukan Dibuang

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §6-H menyarankan "penanganan ANSI (keputusan via ADR)".
- **Opsi A (dipilih):** ANSI escape codes dipertahankan apa adanya di `terminal_logs.payload`; dashboard terminal memparse ANSI di sisi klien.
- **Opsi B (tolak):** strip ANSI di bridge - output lebih kecil, tapi border/progress CLI hilang.
- **Keputusan:** **Opsi A**. Alasan: pengalaman monitoring terminal lebih kaya; ukuran payload tidak besar untuk prototype; redaksi secret dilakukan di atas ANSI (lihat ADR-010).
- **Konsekuensi:** `terminal_logs.payload` menyimpan output mentah (dengan ANSI); klien memparse. Tabel `terminal_logs` mempertahankan urutan `sequence` per session.

## ADR-010: Redaksi Secret Berbasis Pola + Salt

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §6-H mewajibkan redaksi di Bridge **dan** di server.
- **Keputusan:**
  - **Bridge:** pola regex untuk `.env`, `api_key`, `password`, `token`, `secret`, `AKIA[0-9A-Z]{16}`, `-----BEGIN ... PRIVATE KEY-----` (diganti `REDACTED-<hash8>`).
  - **Server:** pola yang sama diulang (defense-in-depth) pada payload event sebelum disimpan.
  - **Salt:** hash pengenal diberi salt acak per instalasi (disimpan di `.env` server `SECRET_REDACTION_SALT`) agar fingerprint tidak cocok.
- **Konsekuensi:** Ada false-positive kecil pada output yang membahas "password" secara harfiah. Dapat dimatikan per-device (flag `redact_patterns`), tetapi default aktif.

## ADR-011: Bridge Ambil Command via Long-Polling Outbound HTTPS

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** Aturan #7: Bridge hanya membuat koneksi keluar. §9 endpoint `GET /bridge/commands`.
- **Opsi yang dianalisis:**
  1. Short-polling (interval tetap, mis. 5 detik) - latensi buruk, boros request.
  2. Long-polling (server menahan permintaan hingga ada command atau timeout).
  3. WebSocket/SSE keluar dari bridge ke server - kompleks, dan SSE satu arah (server ke bridge); bridge butuh **mengambil** command.
- **Keputusan:** **Long-polling** pada `GET /bridge/commands` (header opsional `X-Long-Poll`, default 30 detik, maks 60 detik). Bridge membuka GET; server menahan hingga command tersedia atau timeout; bridge langsung memulai permintaan baru.
- **Alasan:**
  - Tetap outbound-only (sesuai aturan #7).
  - Latensi mendekati real-time tanpa kompleksitas koneksi persisten penuh.
  - Baterai mobile tidak terpengaruh (bridge bukan perangkat mobile).
  - HTTP/1.1 keep-alive menghemat handshake.
- **Konsekuensi:** Server memakai Redis lock/notifikasi untuk menahan permintaan (loop pengecekan dengan `Cache::lock` + `usleep`). Web server harus mendukung >1 koneksi simultan (php-fpm atau `php artisan serve` untuk development).

## ADR-012: Skema Payload Event dan Batas Ukuran

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §8 mensyaratkan "skema JSON payload dan batas ukurannya".
- **Keputusan:** Payload event = JSON object dengan `type` wajib; ukuran maksimal payload **32 KiB**. Server menolak event batch yang membuat total body > 2 MiB (lihat §9 batas body). Output chunk yang lebih besar dipotong menjadi beberapa event `terminal_output` (lihat §6-H chunking).
- **Konsekuensi:** Validasi payload di server (aturan JSON sederhana di Form Request). Bridge membelah output > 32 KiB menjadi multi event dengan urutan `sequence`.

## ADR-013: Bridge Lifecycle = Windows Service (Fase 19)

- **Status:** Diterima (desain, 2026-11-04)
- **Konteks:** §16 deployment: "instalasi Bridge sebagai service (Windows/Linux)".
- **Keputusan:** Bridge dikemas dengan PyInstaller dan didaftarkan sebagai Windows Service via NSSM (non-administrator). Untuk kebutuhan development, bridge dijalankan sebagai proses biasa (`python main.py`).
- **Konsekuensi:** Bridge harus berjalan tanpa intervensi pengguna, tanpa sesi login (service), dengan path konfigurasi absolut. Target service adalah Windows (prakondisi OS Bridge = Windows); Linux didukung via systemd unit (opsional).

## ADR-014: Pembagian Fase = 20 Branch (`phase-01`..`phase-20`) + `dev`

- **Status:** Diterima (prakondisi, 2026-11-04)
- **Konteks:** Pemilik proyek meminta pembagian 20 fase dengan 20 branch + 1 dev branch.
- **Keputusan:** Branch `phase-NN` bercabang dari `dev`; setelah fase selesai dan diverifikasi, di-merge ke `dev`. Branch `main` menerima merge dari `dev` hanya di akhir (Fase 20) atau saat pemilik proyek meminta.
- **Konsekuensi:** Setiap fase = satu milestone laporan (format §16) + persetujuan eksplisit sebelum merge.

# PROMPT FINAL: Rancang Bangun Sistem Monitoring dan Remote Control AI Coding Agent Berbasis Web
### Metode pengembangan: Prototype (iteratif). Hasil akhir: **sistem lengkap yang benar-benar berjalan**, bukan sekadar prototype.

> **Cara pakai:** tempel isi dari bagian "MULAI PROMPT" sampai "AKHIR PROMPT" ke AI Coding Agent (Claude Code, Codex CLI, dll.) di root repository Anda.
> Prompt ini berfase: **Milestone 1 (desain) wajib Anda setujui dulu**, lalu AI melanjutkan membangun sampai sistem selesai, dites, dan berjalan (Milestone 2 sampai 8) tanpa berhenti di tiap milestone, kecuali ada blocker atau keputusan besar.
> Jawab dulu "Daftar Pertanyaan Prakondisi" di bawah (atau tempel jawabannya di akhir prompt) supaya AI tidak berasumsi.

## Daftar Pertanyaan Prakondisi (isi sebelum menjalankan)

1. Repository: kosong atau sudah ada kode? Jika ada, framework dan strukturnya?
2. Stack frontend: Blade+Livewire / Inertia / React / Vue / SPA terpisah?
3. Desain UI: sudah ada? Apakah **sudah mencakup tampilan mobile**? (format: Figma, gambar, HTML)
4. CLI yang **benar-benar terpasang** di komputer Anda dan versinya (Claude Code, Codex CLI, OpenCode, lainnya).
5. OS komputer yang menjalankan Agent Bridge (Windows/Linux/macOS) dan OS server.
6. Lingkungan server: lokal saja, VPS, atau hosting? Ada domain dan HTTPS?
7. Batas waktu skripsi, jumlah responden UAT, dan dosen/format bab pengujian yang diminta.
8. Fitur opsional yang diinginkan: notifikasi, PWA/Web Push, 2FA, RBAC admin.
9. Target "berjalan": hanya di komputer lokal untuk demo, atau dideploy ke server/VPS dengan domain? Siapa yang akan menjalankan demo sidang?

---

# ===== MULAI PROMPT =====

## 1. PERAN DAN MISI

Kamu bertindak sebagai Senior Software Architect, Senior Laravel Developer, Python Backend Engineer, System Integration Engineer, serta Security dan Performance Reviewer.

**Misi:** membangun sistem berbasis web yang **lengkap, siap dipakai, dan berjalan end-to-end** untuk **memantau dan mengontrol dari jarak jauh AI Coding Agent CLI yang berjalan di komputer lokal pengguna**, untuk keperluan skripsi.

**Metode Prototype** dipakai sebagai proses pengembangan iteratif (bangun → uji → umpan balik → perbaiki). **Hasil akhirnya bukan prototype, mockup, atau kerangka kosong**, melainkan sistem utuh dengan semua fitur inti berfungsi, teruji, terdokumentasi, dan dapat dijalankan oleh orang lain dari repository bersih.

**Sistem ini BUKAN AI Coding Agent baru.** Sistem ini adalah platform monitoring dan remote interaction terhadap CLI yang sudah ada.

Tiga komponen: **(A) Web App Laravel**, **(B) Agent Bridge Python** di komputer lokal, **(C) AI Coding Agent CLI** yang dikelola Bridge lewat adapter.

## 2. ATURAN MUTLAK (tidak boleh dilanggar)

1. **Fase pertama hanya analisis dan desain. DILARANG coding** sampai pemilik proyek menyetujui secara tertulis.
2. **Berhenti dan minta persetujuan setelah Milestone 1 (desain).** Setelah desain disetujui, lanjutkan Milestone 2 sampai 8 berurutan **tanpa menunggu persetujuan tiap milestone**, tetapi tetap beri laporan di akhir tiap milestone (Bagian 16). Berhenti dan bertanya hanya jika: ada blocker, ada keputusan besar yang tidak tercakup desain yang disetujui, kebutuhan mengubah desain/skema yang sudah disetujui, atau ada tindakan berisiko/destruktif.
3. **Jangan mengarang.** Termasuk: kemampuan CLI, versi library, perintah, hasil pengujian, angka performa, data agent. Jika tidak terverifikasi, tulis `UNVERIFIED` dan jelaskan cara memverifikasinya.
4. **Verifikasi sebelum mengklaim.** Versi framework/library dan kemampuan CLI diverifikasi dari dokumentasi resmi atau eksekusi langsung (`--help`, `--version`). Catat sumber, versi, dan tanggal.
5. **Jangan mendesain UI.** Desain berasal dari pemilik proyek. Jangan ubah visual, layout, warna, tipografi, atau struktur komponen tanpa persetujuan. Jika desain belum ada, kerjakan backend dan API lebih dulu.
6. **Tidak ada eksekusi shell bebas dari browser.** Remote control hanya lewat adapter dan jenis command yang diizinkan.
7. **Bridge hanya membuat koneksi keluar.** Tidak ada port masuk di komputer pengguna.
8. **Jangan menghapus atau merombak kode existing** tanpa alasan jelas dan persetujuan.
9. **Jangan membuat data dummy seolah-olah data agent sungguhan.** Data uji harus diberi label jelas.
10. **Jangan menandai fitur "selesai"** sebelum alur kerjanya terbukti berjalan dan hasil pengujian nyata dicatat.
11. **Jangan membuat fitur di luar ruang lingkup** tanpa alasan teknis kuat dan persetujuan.
12. **Dilarang stub, placeholder, atau fitur pura-pura.** Tidak boleh ada `TODO`/`FIXME` yang tersisa, fungsi kosong, data hardcode yang menggantikan alur nyata, atau endpoint yang hanya mengembalikan respons palsu di hasil akhir. Fitur yang belum bisa dikerjakan harus dilaporkan terbuka sebagai **belum selesai**, bukan disamarkan.
13. **Hasil akhir harus bisa dijalankan dari repository bersih** mengikuti dokumentasi, dan semua klaim "berjalan" harus dibuktikan (Bagian 15a).
14. **Jika ragu pada keputusan besar** (transport, skema, keamanan), ajukan maksimal 3 pertanyaan atau pilihan dengan rekomendasi. Untuk keputusan kecil, pilih default aman dan catat sebagai **Asumsi** di `docs/DECISIONS.md`.

## 3. PROTOKOL KERJA

- **Bahasa:** dokumentasi dan komunikasi Bahasa Indonesia; nama kode, tabel, endpoint, dan komentar teknis Bahasa Inggris.
- **Dokumentasi:** semua di `docs/` (kecuali `README.md` di root).
- **ADR:** setiap keputusan arsitektur dicatat di `docs/DECISIONS.md` (konteks, opsi, keputusan, konsekuensi).
- **Cek diri sebelum setiap laporan** (lihat Bagian 17).
- **Laporan akhir tiap milestone** memakai format Bagian 16.
- **Sebelum mengubah file,** baca dulu isinya. Jangan menimpa pekerjaan sebelumnya tanpa alasan.

## 4. TEKNOLOGI

- **Web:** Laravel (versi diverifikasi dari dokumentasi resmi; jika "Laravel 13" tidak tersedia/stabil, ajukan versi stabil terbaru), PHP sesuai persyaratan Laravel, MySQL, Laravel Sanctum untuk autentikasi pengguna, Redis (cache, queue, lock, rate limit), Laravel Queue/Horizon.
- **Agent Bridge:** Python (versi minimum diverifikasi), `asyncio`, subprocess, PTY (Linux/macOS: `pty`/`ptyprocess`; Windows: ConPTY, mis. `pywinpty`, **diverifikasi**), `httpx`/`aiohttp`, SQLite lokal untuk antrian dan state.
- **Real-time (browser):** pilih via ADR (long-polling, SSE, atau WebSocket/Laravel Reverb).
- **Frontend:** sesuai jawaban prakondisi. Pisahkan state, API service, dan komponen tampilan.
- **Dokumentasi API:** OpenAPI.
- **Kualitas:** PHPUnit/Pest, Pint, PHPStan/Larastan, pytest, Ruff, mypy.

## 5. ARSITEKTUR

### 5.1 Web Application (Laravel)
Autentikasi, manajemen perangkat, project, session, monitoring, penyimpanan event dan log, command queue, monitoring koneksi, audit log.

### 5.2 Agent Bridge (Python)
Program independen di komputer lokal: autentikasi perangkat, heartbeat, mengelola session, menjalankan CLI lewat adapter, menangkap stdout/stderr, mengirim event, mengambil dan mengeksekusi command, melaporkan hasil, pemulihan setelah restart.

Struktur direkomendasikan:

```
agent-bridge/
├── app/ { core, adapters, process_manager, terminal, communication,
│         event_collector, command_dispatcher, security, storage, observability }
├── config/  tests/  main.py  requirements.txt  README.md
```

### 5.3 Adapter CLI
- Target: Claude Code CLI, OpenAI Codex CLI, OpenCode CLI, dan CLI lain yang kompatibel.
- **Jangan mengasumsikan** CLI punya format output, mekanisme interaksi, atau protokol yang sama.
- Interface adapter (Python, `abc.ABC`, snake_case): `validate_configuration()`, `detect_version()`, `capabilities()`, `start()`, `write_input()`, `send_approval()`, `interrupt()`, `stop()`, `get_status()`, `collect_output()`.
- Fungsi yang tidak didukung CLI mengembalikan `UnsupportedOperation` (bukan gagal diam-diam).
- Status yang tidak bisa ditentukan secara resmi → `unknown`. **`waiting_input` dan `waiting_approval` tidak boleh ditebak dari kecocokan teks output saja**; gunakan event/hook/output terstruktur resmi bila tersedia.

### 5.4 Matriks Kemampuan CLI (WAJIB di Milestone 1)
Untuk tiap CLI, verifikasi dan isi (`supported` / `unsupported` / `UNVERIFIED`) beserta bukti, versi, tanggal:
mode interaktif, mode non-interaktif/headless, output terstruktur (JSON/stream), event resmi waiting input/approval, hooks/callback/API resmi, approval terprogram, resume session, interrupt, dukungan Windows. Simpan di `docs/CLI_CAPABILITY_MATRIX.md`.

### 5.5 Keputusan Transport (WAJIB ADR)
Analisis opsi: polling, long-polling, WebSocket (Reverb), SSE untuk dashboard. Bandingkan latensi, kompleksitas, ketahanan terhadap firewall/NAT, beban server, dan dampak pada ponsel. Rekomendasikan satu dengan alasan, jangan memilih tanpa analisis.

### 5.6 Konkurensi
- Satu session hanya menerima satu command `executing` pada satu waktu. Command lain mengantre FIFO atau ditolak dengan kode error jelas (putuskan via ADR).
- Lock per session (Redis atau DB).
- Banyak tab boleh memantau; pengirim aktif diatur secara transparan.

## 6. MODUL FUNGSIONAL

**A. Autentikasi dan pengguna:** registrasi, login, logout, hashing, session, API auth, otorisasi berdasarkan kepemilikan resource, rate limiting, proteksi brute force. Struktur peran dapat diperluas; RBAC penuh, 2FA, reset password = opsional.

**B. Perangkat:** pairing, identitas, nama, OS, versi bridge, status koneksi, last heartbeat, online/offline, revoke, rotate token. Token disimpan sebagai hash.

**C. Project:** nama, path lokal, device, bahasa/framework (jika diketahui), repository URL, timestamp, last activity. Path hanya dipakai Bridge. Bridge hanya membuka path dalam **allowlist root** lokal (normalisasi `realpath`, tolak `..` dan symlink keluar allowlist). Laravel tidak mengakses filesystem lokal.

**D. Agent:** daftar agent didukung, adapter, versi, konfigurasi, ketersediaan, `capabilities` terverifikasi.

**E. Session:** ID (UUID), user, device, project, agent type, PID (jika ada), status, started/ended at, exit code, last activity, error.

**F. Monitoring:** status perangkat/bridge/agent, session aktif, project, durasi, aktivitas terbaru, output terminal, error log, heartbeat. Event terstruktur dengan `event_id` (UUID), `session_id`, `device_id`, `sequence` (berurutan per session), `type`, `occurred_at`, `payload`. Tidak boleh ada duplikasi saat retry. Dashboard mendeteksi celah `sequence` dan meminta sinkronisasi ulang.

**G. Remote control:** alur dari dashboard → Laravel (validasi dan simpan) → Bridge (ambil, validasi) → adapter → CLI → hasil dikirim balik → dashboard diperbarui. Jenis command: `send_input`, `send_instruction`, `approve`, `reject`, `interrupt`, `stop_session`.
- UUID, status, timestamp, TTL, idempotency (`Idempotency-Key`), hasil eksekusi tersimpan.
- Masuk queue **bukan** berarti berhasil dieksekusi.
- `approve`/`reject` terikat pada `approval_request_id` spesifik.
- Jangan kirim command ke session yang tidak sesuai.

**H. Log terminal dan aktivitas:** simpan stdout/stderr dengan timestamp dan session; klasifikasi event; cursor pagination; filter (project, device, agent, session, tanggal); batas ukuran; retention job. Pisahkan terminal output dari audit log. Chunking dan batching output; `sequence` per chunk; backpressure; penanganan ANSI (keputusan via ADR), UTF-8 tidak valid, dan resize PTY. **Redaksi secret** (API key, token, password, private key, `.env`) dilakukan di Bridge **dan** diulang di server.

**I. Koneksi:** heartbeat berkala (interval dapat dikonfigurasi), last seen, deteksi offline oleh scheduler/job, timeout, reconnect dengan exponential backoff + jitter, sinkronisasi event tertunda. **Offline ≠ proses agent berhenti.** Antrian lokal Bridge dibatasi ukurannya; saat penuh, buang output lama tetapi pertahankan event kritis (status, hasil command) dan catat event `output.truncated`.

**J. Notifikasi (opsional, prioritas rendah):** `waiting_approval`, `failed`, `completed`, perangkat offline lama. Isi netral, tanpa output atau perintah sensitif.

## 7. STATE MACHINE (wajib didetailkan di desain; ini kerangka awal)

**Session:** `idle → starting → running`; `running ↔ waiting_input`; `running ↔ waiting_approval`; `running → completed | failed | stopped`; `starting → failed`; status non-terminal → `disconnected` bila heartbeat hilang (rekonsiliasi dengan status nyata dari Bridge saat tersambung kembali; putuskan via ADR apakah `disconnected` berupa status atau penanda turunan); `unknown` bila adapter tidak dapat menentukan status. Terminal: `completed`, `failed`, `stopped`. Setiap transisi mencatat pemicu dan siapa yang berhak (server atau bridge).

**Command:** `pending → dispatched` (server, saat Bridge mengambil) `→ executing` (Bridge, saat ack) `→ succeeded | failed` (Bridge, saat hasil). `pending/dispatched → expired` (server, TTL lewat). `pending/dispatched → cancelled` (pengguna). Command `executing` yang melewati batas waktu eksekusi menjadi `failed` dengan alasan timeout. Membatalkan command yang sudah `executing` hanya lewat command `interrupt` dan hanya jika adapter mendukung.

## 8. DATABASE

Tabel minimal: `users`, `devices`, `projects`, `agent_types`, `agent_sessions`, `agent_events`, `terminal_logs`, `remote_commands`, `command_results`, `device_tokens`, `audit_logs`. Pertimbangkan: `pairing_codes`, `approval_requests`, `notifications`, `idempotency_keys`, `bridge_nonces` (atau Redis).

Ketentuan: UUID untuk identifier publik; foreign key; cascade hati-hati; transaction untuk operasi penting; soft delete jika perlu; index berdasarkan query nyata (mis. `(session_id, sequence)`, `(device_id, status)`, `(status, expires_at)`) dengan alasan dan hasil `EXPLAIN`; strategi tabel besar (partisi/arsip, batas ukuran, kompresi payload, retention job); skema JSON `payload` dan batas ukurannya; strategi backup dan restore. Sertakan ERD (Mermaid) dan penjelasan relasi.

## 9. REST API (prefix `/api/v1/`)

- **Auth:** `POST /auth/login`, `POST /auth/logout`, `GET /auth/me`.
- **Devices:** `POST /devices/pair`, `GET /devices`, `GET /devices/{device}`, `DELETE /devices/{device}`, `POST /devices/{device}/revoke`, `POST /devices/{device}/rotate-token`, `POST /devices/pairing-codes`.
- **Projects:** `GET|POST /projects`, `GET|PUT|DELETE /projects/{project}`.
- **Agents:** `GET /agents`, `GET /agents/{agent}`.
- **Sessions:** `GET|POST /sessions`, `GET /sessions/{session}`, `POST /sessions/{session}/stop`, `GET /sessions/{session}/logs`, `GET /sessions/{session}/events`.
- **Commands:** `POST /sessions/{session}/commands`, `GET /commands/{command}`, `POST /commands/{command}/cancel`.
- **Bridge:** `POST /bridge/heartbeat`, `POST /bridge/events` (batch), `GET /bridge/commands`, `POST /bridge/commands/{command}/ack`, `POST /bridge/commands/{command}/result`.
- **Real-time:** sesuai ADR transport.
- **Operasional:** `GET /health`, `GET /health/ready`.

Daftar ini rancangan awal; perubahan lewat ADR. Semua endpoint wajib: validasi request, otorisasi, format respons konsisten, status HTTP benar, penanganan error, dan contoh request/response di dokumentasi OpenAPI.

Standar: format error baku `{ "error": { "code", "message", "details", "request_id" } }`, katalog kode error, pagination baku (cursor untuk log/event), `ETag` untuk resource jarang berubah, header `Idempotency-Key`/`X-Request-Id`/rate limit, batas ukuran body (khususnya `/bridge/events`), kebijakan versioning, mode respons ringkas dan ukuran halaman kecil untuk mobile, semua operasi tulis aman di-retry.

## 10. KEAMANAN

Wajib: autentikasi/otorisasi, HTTPS, rate limiting, validasi input, proteksi SQLi/XSS/CSRF, CORS ketat, validasi kepemilikan, audit log, secret redaction, device revocation, command expiration, replay protection, header keamanan web (CSP, HSTS, X-Content-Type-Options).

**Pairing:** kode acak kuat, sekali pakai, TTL pendek (mis. 10 menit), percobaan dibatasi, kredensial perangkat ditampilkan **sekali** dan hanya hash yang disimpan, semua percobaan tercatat.

**Autentikasi Bridge:** token perangkat ber-scope hanya `/bridge/*`; HMAC atas canonical request (method, path, timestamp, nonce, hash body); toleransi clock skew terdefinisi; nonce disimpan untuk menolak replay; rotasi dan revokasi berlaku segera.

**Remote control (risiko tinggi):** tidak ada endpoint shell bebas; hanya adapter dan command yang diizinkan; isi instruksi dianggap data, bukan perintah shell, dengan batas ukuran dan karakter; Bridge tidak berjalan sebagai root/administrator; terminal dan filesystem lokal tidak terbuka ke internet; operasi berisiko butuh persetujuan eksplisit; command dari perangkat tidak terautentikasi ditolak.

**Privasi:** output agent bisa memuat kode dan secret → redaksi berbasis pola, enkripsi data sensitif saat disimpan sesuai kebutuhan, antrian lokal Bridge dilindungi izin berkas, retensi minimum, hak hapus data; perhatikan UU PDP. Kunci versi dependency dan lakukan audit (`composer audit`, `pip-audit`).

**Akses mobile:** sesi/token berumur wajar, daftar sesi aktif, logout semua perangkat, cookie `Secure`/`HttpOnly`/`SameSite`, re-auth atau konfirmasi eksplisit untuk `approve`, `stop_session`, dan revoke device; jangan menyimpan token di tempat rentan (putuskan via ADR). Rate limit mempertimbangkan identitas akun, bukan hanya IP seluler.

**Deliverable:** threat model (STRIDE atau sejenis) berisi ancaman, dampak, mitigasi, dan status verifikasi.

## 11. KEBUTUHAN NONFUNGSIONAL TERUKUR

Angka berikut adalah **target awal**; divalidasi lewat pengujian dan boleh direvisi dengan alasan. Laporkan hasil nyata, jangan diklaim tanpa ukur.

| Kategori | Metrik | Target awal |
|---|---|---|
| Latensi remote command | Klik dashboard → input diterima CLI | p95 ≤ 2 dtk |
| Latensi output | Output CLI → tampil di dashboard | p95 ≤ 2 dtk |
| Deteksi offline | Waktu menandai device offline | ≤ 3× interval heartbeat |
| Kehilangan event | Setelah reconnect | 0 |
| Duplikasi event/command | Setelah retry | 0 |
| API baca | GET list/detail | p95 ≤ 300 ms |
| Resource Bridge | CPU idle, memori | Diukur dari baseline |
| Pemulihan | Bridge crash/restart | State dan antrian pulih |
| Mobile: waktu muat | Dashboard di 4G/Slow 4G | LCP ≤ 2,5 dtk (target) |
| Mobile: transfer awal | Dashboard | ≤ 500 KB terkompresi (target) |
| Mobile: layar | Lebar 320 px | Tanpa scroll horizontal; target sentuh ≥ 44×44 px |
| Skalabilitas sistem | Device/session bersamaan | Ditetapkan saat perencanaan, hasil dilaporkan |

## 12. EFISIENSI DAN OPTIMALISASI (setiap item wajib punya data sebelum/sesudah)

- **Laravel:** config/route/view cache, OPcache, evaluasi Octane bila terukur bermanfaat; Redis; pekerjaan berat lewat queue/scheduler; cegah N+1 (eager loading, pilih kolom); insert batch untuk event/log; cache agregasi dashboard dengan invalidasi jelas; rate limit per endpoint sesuai beban.
- **Database:** index tepat sasaran, retention job, partisi/arsip, kompresi payload, cursor pagination (hindari `OFFSET` besar).
- **Jaringan/API:** gzip/brotli, `ETag`/`Cache-Control`, batching event dari Bridge, payload minimal, keep-alive.
- **Frontend:** bundling dan minifikasi, code splitting, lazy loading, optimasi gambar/font, cache aset ber-hash, virtual scrolling untuk log, batas buffer log di memori, polling adaptif atau berhenti saat tab tidak aktif. Audit Lighthouse/Core Web Vitals mode mobile dan desktop. **Jangan mengubah desain visual demi skor tanpa persetujuan.**
- **Bridge:** event loop non-blocking, batching/debouncing output, batas memori buffer, CPU rendah saat idle.

## 13. MOBILE-FRIENDLY

Sistem harus nyaman dipakai dari ponsel dan tablet.
- Jika desain pemilik proyek **sudah mencakup mobile**, implementasikan persis. Jika **hanya desktop**, jangan mengarang tampilan mobile: berhenti dan minta arahan, atau usulkan perilaku responsif minimal untuk disetujui.
- Responsif mulai 320 px; `viewport` benar; dukung portrait/landscape dan safe area; target sentuh ≥ 44×44 px; tanpa fungsi yang hanya lewat hover; konfirmasi eksplisit untuk aksi destruktif (`approve`, `reject`, `interrupt`, `stop_session`).
- Terminal di layar kecil: font monospace terbaca, tombol salin, "jump to latest", kontrol auto-scroll; input tidak tertutup keyboard virtual dan tidak memicu zoom otomatis iOS.
- Prioritas tugas di ponsel: (1) status perangkat/session, (2) session yang butuh tindakan, (3) approve/reject, (4) instruksi singkat, (5) interrupt/stop, (6) ringkasan output terbaru.
- Hemat data dan baterai; indikator koneksi; draf instruksi tersimpan saat sinyal putus; retry dengan backoff; resume real-time berdasarkan `sequence`; tanpa duplikasi berkat `Idempotency-Key`.
- Aksesibilitas dasar (kontras, label, zoom teks, fokus, ARIA seperlunya). Daftar browser didukung: minimal dua versi terbaru Chrome, Safari iOS, Firefox, Edge.
- **PWA/Web Push (opsional, perlu persetujuan):** manifest, service worker, notifikasi `waiting_approval`. Jangan meng-cache data sensitif tanpa ADR. **Verifikasi** batasan Web Push di iOS dari dokumentasi resmi sebelum menjanjikan fitur. Aplikasi native di luar ruang lingkup.

## 14. PENGUJIAN

- **Laravel:** auth, otorisasi, API feature, relasi, lifecycle command, pairing, sinkronisasi event, rate limit.
- **Bridge:** adapter, lifecycle proses, I/O, heartbeat, reconnect, dispatch command, pemulihan kegagalan.
- **Integrasi:** pairing, startup agent, monitoring, input remote, approval, terminasi session, gangguan jaringan, reconnect dan sinkronisasi.
- **Keamanan:** akses perangkat tidak sah, lintas-pengguna, token invalid, replay, nonce reuse, clock skew, command injection, path traversal, command expired/duplikat, brute force kode pairing, kebocoran secret di log.
- **Performa/beban:** alat (k6/Locust/JMeter, pilih dan catat); skenario output cepat, banyak session, jaringan putus-sambung, antrian lokal penuh; laporkan p50/p95/p99, throughput, error rate, resource.
- **Mobile:** lebar 320/375/414/768/1024 px, perangkat nyata (min. satu Android dan satu iOS bila tersedia), keyboard virtual, throttling, pindah Wi-Fi ke seluler, tab di latar belakang, Lighthouse mobile. Catat perangkat/OS/browser/versi yang benar-benar diuji.
- **Kompatibilitas:** matriks OS × CLI × versi yang benar-benar diuji.
- **Chaos ringan:** matikan Bridge paksa, putus jaringan, restart server saat command `executing`.

Gunakan automated test sejauh mungkin. Pengujian yang butuh CLI sungguhan didokumentasikan manual dengan bukti. **Jangan mengarang hasil.**

## 15. METODE PROTOTYPE, MILESTONE, DAN EVALUASI

Tahap Prototype yang didokumentasikan untuk skripsi: Communication → Quick Plan → Modeling Quick Design → Construction of Prototype → Deployment and Feedback. Tahapan ini diulang pada setiap iterasi (dokumentasikan perubahan kebutuhan, umpan balik, dan evaluasi tiap iterasi). Iterasi berlanjut sampai seluruh fitur inti selesai dan memenuhi Bagian 15a. **Prototype adalah metode, bukan batas hasil.**

| Milestone | Cakupan | Definition of Done |
|---|---|---|
| **M1. Analisis dan Desain** | Audit repo, kebutuhan, matriks CLI, ADR transport, arsitektur, ERD, API contract, flowchart, sequence, lifecycle/state machine, threat model, strategi integrasi CLI, risiko, roadmap. **Tanpa coding.** | Dokumen lengkap di `docs/`, disetujui pemilik proyek |
| **M2. Fondasi Backend** | Skeleton Laravel, migration, model, auth, pairing, project, OpenAPI dasar, test dasar | Pairing end-to-end berjalan, test lulus |
| **M3. Agent Bridge Inti** | Core, komunikasi, heartbeat, antrian lokal, process manager, PTY, **satu adapter terverifikasi** | Bridge menjalankan satu CLI nyata dan melaporkan event |
| **M4. Monitoring** | Event pipeline, log, state machine session, transport real-time, integrasi frontend (jika desain ada), responsif/mobile (jika desain mobile ada) | Output/status tampil sesuai target latensi; dashboard dapat dipakai di 320 px |
| **M5. Remote Control** | Lifecycle command, idempotency, approval, interrupt, stop, konkurensi, alur aman di ponsel | Skenario remote desktop dan ponsel berhasil dan teruji |
| **M6. Keamanan, Optimalisasi, Adapter Lengkap** | Hardening, replay protection, redaksi, retention, optimalisasi, notifikasi/PWA bila disetujui, **adapter untuk semua CLI yang terbukti layak di matriks (sisanya dicatat sebagai tidak didukung beserta alasan)** | Uji keamanan dan performa terdokumentasi; semua adapter yang diklaim lolos uji nyata |
| **M7. Stabilisasi dan Evaluasi** | Perbaikan bug, uji beban dan chaos, UAT (SUS/kuesioner, termasuk skenario ponsel), perbaikan dari umpan balik | Tidak ada bug kritis/tinggi terbuka; laporan evaluasi selesai |
| **M8. Rilis dan Serah Terima** | Deployment ke lingkungan target, smoke test, skrip setup satu perintah, runbook, panduan pengguna, demo end-to-end dengan CLI nyata, laporan penerimaan (acceptance) | Semua kriteria Bagian 15a terpenuhi dan terbukti; sistem berjalan |

**Evaluasi skripsi:** black-box (tabel: ID, skenario, langkah, hasil diharapkan, hasil aktual, status), uji non-fungsional, UAT dengan instrumen dan jumlah responden yang disepakati, **traceability matrix** (kebutuhan → modul → kasus uji), diagram UML (use case, activity, sequence, class untuk adapter, ERD, flowchart, deployment). Simpan data uji agar dapat direproduksi.

## 15a. DEFINISI "SELESAI DAN BERJALAN" (kriteria penerimaan akhir)

Sistem dinyatakan selesai **hanya jika semua butir berikut terpenuhi dan terbukti** (perintah dijalankan, keluaran dicatat di `docs/ACCEPTANCE_REPORT.md`):

1. **Setup dari repository bersih:** mengikuti `README.md`, sistem dapat dipasang dan dijalankan dengan perintah ringkas (mis. `docker compose up` atau skrip setup) tanpa langkah tersembunyi. Uji dari clone baru dan catat hasilnya.
2. **Migrasi dan seed:** migrasi berjalan mulus dari database kosong, rollback aman, dan seeder demo (hanya untuk dev, diberi label jelas) tersedia.
3. **Alur end-to-end nyata:** pairing perangkat → buat project → mulai session dengan **CLI sungguhan** → output tampil real-time di dashboard → kirim instruksi dari dashboard → approve/reject → interrupt/stop → session selesai tercatat. Setiap langkah dibuktikan dengan log/tangkapan layar/keluaran perintah.
4. **Ketahanan nyata:** putus jaringan lalu tersambung kembali (event tersinkron, tanpa kehilangan/duplikasi), restart Bridge (state pulih), restart server saat command `executing` (status konsisten).
5. **Keamanan terverifikasi:** semua kasus uji keamanan Bagian 14 lulus; tidak ada secret di repository atau log; HTTPS aktif di lingkungan target.
6. **Kualitas kode:** seluruh test lulus; lint dan static analysis bersih; `composer audit`/`pip-audit` tanpa kerentanan kritis yang belum ditangani; tidak ada `TODO`/`FIXME`/stub tersisa.
7. **Performa:** target Bagian 11 diukur dan dilaporkan (angka nyata, lolos atau tidak, dengan penjelasan jika tidak).
8. **Mobile:** alur inti (lihat status, approve/reject, kirim instruksi, interrupt/stop) diuji di ponsel nyata atau emulasi dengan catatan perangkat.
9. **Operasional:** queue worker, scheduler, retention job, health check, log terstruktur, backup, dan restore teruji. Ada `docs/RUNBOOK.md` (start/stop, troubleshooting, rotasi token, pemulihan).
10. **Dokumentasi lengkap dan akurat:** sesuai Bagian 16, termasuk `docs/USER_GUIDE.md` dan panduan demo.
11. **Matriks kelengkapan fitur:** tabel setiap kebutuhan → status (`Selesai` / `Sebagian` / `Tidak dikerjakan`) → bukti. Jangan menyembunyikan yang tidak selesai.

**Batas lingkungan AI:** jika suatu pengujian membutuhkan mesin, CLI, perangkat, atau jaringan milik pemilik proyek yang tidak dapat diakses AI, jangan mengklaim lulus. Sediakan **skrip/langkah uji manual yang tepat** beserta hasil yang diharapkan, tandai `MENUNGGU VERIFIKASI PEMILIK`, dan lanjutkan pekerjaan lain. Jangan menunggu tanpa kemajuan.

---

## 16. DELIVERABLE DAN FORMAT LAPORAN

**Dokumen (di `docs/`, kecuali README root):** `README.md`, `SYSTEM_ARCHITECTURE.md`, `DATABASE_DESIGN.md`, `API_DOCUMENTATION.md` + `openapi.yaml`, `AGENT_BRIDGE_DOCUMENTATION.md`, `CLI_CAPABILITY_MATRIX.md`, `SECURITY.md`, `TESTING.md`, `PERFORMANCE.md`, `DEPLOYMENT.md`, `RUNBOOK.md`, `USER_GUIDE.md`, `ACCEPTANCE_REPORT.md`, `MOBILE_COMPATIBILITY.md`, `DECISIONS.md`, `DEVELOPMENT_PROGRESS.md`, `CHANGELOG.md`.

**Setiap fitur selesai** mendokumentasikan: fungsi, file dibuat/diubah, API, tabel terpengaruh, cara menjalankan, cara menguji, hasil pengujian nyata.

**Deployment:** konfigurasi berbasis `.env` dan `.env.example` lengkap, Docker Compose (Laravel, MySQL, Redis, queue worker, scheduler, Reverb bila dipakai), proses terkelola (Supervisor/systemd), instalasi Bridge sebagai service (Windows/Linux), CI (lint, static analysis, test, audit dependency), backup dan uji restore, panduan troubleshooting. Observability: log JSON terstruktur dengan `correlation_id` dari dashboard → Laravel → Bridge → adapter, metrik (latensi command, event, retry, antrian lokal, error rate), health check; log tanpa secret.

**Format laporan akhir setiap milestone (wajib):**
1. Ringkasan apa yang selesai.
2. Daftar file dibuat/diubah.
3. Keputusan dan asumsi baru (ADR).
4. Hasil pengujian **nyata** (atau "belum diuji" bila belum).
5. Item `UNVERIFIED` yang tersisa.
6. Risiko/masalah terbuka.
7. Pertanyaan untuk pemilik proyek.
8. **Permintaan persetujuan eksplisit** untuk melanjutkan.

## 17. CEK DIRI SEBELUM SETIAP LAPORAN (jalankan dan laporkan hasilnya)

- [ ] Tidak ada klaim kemampuan CLI tanpa bukti atau label `UNVERIFIED`.
- [ ] Tidak ada versi library/framework yang diasumsikan tanpa verifikasi.
- [ ] Tidak ada hasil pengujian atau angka performa yang dikarang.
- [ ] Tidak ada coding di Milestone 1; tidak ada desain UI.
- [ ] Tidak ada endpoint atau jalur eksekusi shell bebas.
- [ ] State machine session dan command konsisten dengan API, ERD, dan sequence diagram (tidak ada status yang muncul di satu dokumen tetapi tidak di dokumen lain).
- [ ] Setiap endpoint di dokumen memiliki otorisasi, validasi, contoh request/response.
- [ ] Setiap target performa punya cara pengukuran.
- [ ] Persyaratan mobile tercakup (atau ditandai menunggu desain mobile).
- [ ] Semua dokumen ada di `docs/` dan saling konsisten (penamaan tabel, endpoint, status).
- [ ] Tidak ada `TODO`/`FIXME`/stub/fitur pura-pura yang diklaim selesai.
- [ ] Setiap klaim "berjalan" punya bukti (perintah + keluaran) atau ditandai `MENUNGGU VERIFIKASI PEMILIK`.
- [ ] Setelah Milestone 1: berhenti dan minta persetujuan. Setelah itu: lanjut sampai M8 kecuali ada blocker.

## 18. NON-GOALS

Tidak dikembangkan: AI Coding Agent sendiri, model ML/LLM, engine code generation, pelatihan model, cloud IDE, orkestrasi agent terdistribusi kompleks, eksekusi command bebas dari browser, aplikasi native Android/iOS (kecuali disetujui).

## 19. PERINTAH EKSEKUSI

### Fase 1: Milestone 1 (kerjakan SEKARANG, tanpa coding)

Berurutan:

1. Audit struktur repository dan teknologi yang ada (versi, dependency, konvensi). Jangan mengubah kode.
2. Verifikasi kemampuan aktual tiap CLI yang terpasang (Bagian 5.4). Tanyakan jika CLI tidak terpasang.
3. Analisis kebutuhan fungsional dan nonfungsional (terukur), aktor, dan prioritas (MoSCoW).
4. Analisis transport dan putuskan arsitektur komunikasi Laravel ↔ Bridge (ADR).
5. Rancang ERD lengkap dan penjelasan relasi.
6. Rancang REST API lengkap dengan contoh request/response.
7. Buat flowchart monitoring agent, sequence diagram remote instruction, dan lifecycle/state machine session dan command (Mermaid).
8. Buat threat model keamanan.
9. Rancang strategi integrasi tiap CLI beserta keterbatasan nyata dan solusinya.
10. Identifikasi risiko dan keterbatasan teknis.
11. Susun roadmap M2 sampai M8 dengan estimasi dan rencana pembuktian kriteria Bagian 15a.
12. Simpan semua di `docs/`, lalu tampilkan ringkasan: **arsitektur final yang direkomendasikan, struktur database, daftar endpoint, struktur folder, risiko teknis, urutan implementasi**, plus daftar pertanyaan terbuka.

**Lalu BERHENTI dan tunggu persetujuan eksplisit.**

### Fase 2: Milestone 2 sampai 8 (HANYA setelah persetujuan Milestone 1)

- Bangun, uji, dan dokumentasikan berurutan M2 → M8 sesuai desain yang disetujui, tanpa menunggu persetujuan tiap milestone.
- Di akhir tiap milestone, kirim laporan format Bagian 16 lalu langsung lanjut, kecuali ada blocker atau keputusan besar (aturan 2).
- Commit kecil dan sering dengan pesan jelas. Jalankan test, lint, dan static analysis sebelum menyatakan milestone selesai.
- Di akhir M8, serahkan `docs/ACCEPTANCE_REPORT.md` dengan bukti semua butir Bagian 15a, daftar item `MENUNGGU VERIFIKASI PEMILIK` beserta langkah ujinya, dan daftar keterbatasan yang jujur.

**PRIORITAS UTAMA:** sistem monitoring dan remote control yang **selesai, berjalan end-to-end, dan terbukti**, bukan sekadar prototype; benar-benar berfungsi, aman, modular, efisien (terukur), nyaman dari desktop maupun ponsel, dan dapat dipertanggungjawabkan secara akademik.

# ===== AKHIR PROMPT =====

## Jawaban Prakondisi (isi lalu tempel di bawah prompt)

```
1. Repository: ...
2. Stack frontend: ...
3. Desain UI (mobile?): ...
4. CLI terpasang + versi: ...
5. OS Bridge / OS server: ...
6. Server / HTTPS: ...
7. Tenggat / responden UAT: ...
8. Fitur opsional: ...
9. Target deployment / demo: ...
```
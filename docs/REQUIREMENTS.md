# Kebutuhan Sistem (Requirements)

Dokumen ini berasal dari INSTRUKSIAGENT.md dengan menambahkan hasil verifikasi di mesin pengguna.
Versi: 1.0 | Tanggal: 2026-11-04 | Fase: 1 (analisis, tanpa coding)

## 1. Tujuan

Sistem berbasis web untuk **memantau dan mengontrol dari jarak jauh AI Coding Agent CLI yang berjalan di komputer lokal pengguna**. Sistem ini BUKAN AI Coding Agent baru; ini adalah platform monitoring dan remote interaction terhadap CLI yang sudah ada (Hermes, OpenCode, Claude Code).

## 2. Aktor

| Aktor | Deskripsi |
|---|---|
| Pengguna (User) | Pemilik komputer lokal. Mendaftar, memasangkan perangkat (pairing), memantau sesi agent, mengirim instruksi/approval/interrupt dari dashboard web (desktop atau ponsel). |
| Agent Bridge | Program Python di komputer lokal pengguna. Koneksi keluar ke server, melaporkan event, mengambil dan mengeksekusi command. |
| AI Coding Agent CLI | Program pihak ketiga (Hermes/OpenCode/Claude Code) yang dijalankan dan dikendalikan oleh Bridge lewat adapter. |
| Admin (opsional) | Belum disetujui (RBAC penuh = opsional §6-A). Prototype: single-user, sehingga peran admin tidak diperlukan. |

## 3. Kebutuhan Fungsional (MoSCoW)

Legenda: **M** = Must, **S** = Should, **C** = Could, **W** = Won't (untuk prototype/skripsi).

### Modul A: Autentikasi dan Pengguna (§6-A)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| A1 | M | Registrasi, login, logout, hashing kata sandi, session | Belum ada (Breeze terpasang, perlu disesuaikan) |
| A2 | M | API authentication (Sanctum) untuk Bridge dan dashboard API | Belum ada |
| A3 | M | Otorisasi berbasis kepemilikan resource (user hanya melihat perangkat/project/session miliknya) | Belum ada |
| A4 | M | Rate limiting + proteksi brute force login | Belum ada |
| A5 | S | Logout semua perangkat / daftar sesi aktif | Belum ada |
| A6 | C | RBAC penuh, 2FA, reset password | Opsional (§6-A) — tidak ada di scope kecuali disetujui |

### Modul B: Perangkat (Device) (§6-B)

| ID | Prioritas | Kebutuhan | Status |
|---|-------|---|
| B1 | M | Pairing dengan kode acak kuat, sekali pakai, TTL 10 menit, percobaan dibatasi | Belum ada |
| B2 | M | Identitas perangkat: nama, OS, versi bridge, status koneksi, last heartbeat | Belum ada |
| | M | Revoke dan rotate token; token disimpan sebagai hash | Belum ada |
| B4 | M | Deteksi online/offline via scheduler (≤ 3× interval heartbeat) | Belum ada |

### Modul C: Project (§6-C)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| C1 | M | CRUD project: nama, path lokal, device, bahasa/framework, repository URL, timestamp, last activity | Belum ada |
| C2 | M | Path hanya dipakai Bridge; allowlist root dengan normalisasi `realpath`, tolak `..` dan symlink keluar | Belum ada |
| C3 | M | Laravel tidak mengakses filesystem lokal pengguna | Sesuai rancangan |

### Modul D: Agent (§6-D)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| D1 | M | Daftar agent didukung + adapter + versi + capabilities terverifikasi | Belum ada (matriks fase 1) |
| D2 | M | Deteksi ketersediaan agent di perangkat (cek binary) | Belum ada |

### Modul E: Session (§6-E)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| E1 | M | Session ID (UUID), user, device, project, agent type, PID, status, started/ended at, exit code, last activity, error | Belum ada |
| E2 | M | State machine session (§7) | Belum ada |

### Modul F: Monitoring (§6-F)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| F1 | M | Dashboard: status perangkat/bridge/agent, session aktif, project, durasi, aktivitas terbaru, error log, heartbeat | Belum ada |
| F2 | M | Event terstruktur: `event_id` (UUID), `session_id`, `device_id`, `sequence` (berurutan per session), `type`, `occurred_at`, `payload` | Belum ada |
| F3 | M | Tidak ada duplikasi event saat retry (idempotency via event_id + device_id) | Belum ada |
| F4 | M | Dashboard mendeteksi celah sequence dan minta sinkronisasi ulang | Belum ada |
| F5 | M | Output terminal (stdout/stderr) dengan timestamp per session; cursor pagination; filter (project, device, agent, session, tanggal) | Belum ada |
| F6 | M | Retention job untuk log lama | Belum ada |

### Modul G: Remote Control (§6-G)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| G1 | M | Alur: dashboard → Laravel (validasi+simpan) → Bridge (ambil+validasi) → adapter → CLI → hasil kembali → dashboard diperbarui | Belum ada |
| G2 | M | Jenis command: `send_input`, `send_instruction`, `approve`, `reject`, `interrupt`, `stop_session` | Belum ada |
| G3 | M | Command memiliki UUID, status, timestamp, TTL, idempotency-key, hasil eksekusi tersimpan | Belum ada |
| G4 | M | `approve`/`reject` terikat pada `approval_request_id` spesifik | Belum ada |
| G5 | M | Masuk queue bukan berarti berhasil dieksekusi (status jelas) | Sesuai rancangan |
| G6 | M | Satu command `executing` per session (FIFO queue, lihat ADR-005) | Belum ada |

### Modul H: Log Terminal dan Aktivitas (§6-H)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| H1 | M | Chunking + batching output; `sequence` per chunk; backpressure; batas buffer | Belum ada |
| H2 | M | Penanganan ANSI (ADR-009: dipertahankan), UTF-8 tidak valid, resize PTY | Belum ada |
| H3 | M | Redaksi secret di Bridge dan diulang di server (ADR-010) | Belum ada |
| H4 | M | Pisahkan terminal output dari audit log | Belum ada |
| H5 | M | Retention job + batas ukuran | Belum ada |

### Modul I: Koneksi (§6-I)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| I1 | M | Heartbeat berkala (interval dapat dikonfigurasi) | Belum ada |
| I2 | M | Reconnect dengan exponential backoff + jitter | Belum ada |
| I3 | M | Sinkronisasi event tertunda setelah reconnect | Belum ada |
| I4 | M | Offline ≠ proses agent berhenti (ADR-006) | Sesuai rancangan |
| I5 | M | Antrian lokal Bridge dibatasi ukurannya; saat penuh, buang output lama tapi pertahankan event kritis; catat `output.truncated` | Belum ada |

### Modul J: Notifikasi (§6-J)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| J1 | C | Notifikasi `waiting_approval`, `failed`, `completed`, perangkat offline lama. Isi netral, tanpa output atau perintah sensitif. | Opsional, prioritas rendah (§6-J). PWA/Web Push = opsional perlu persetujuan |

### Modul K: Mobile-Friendly (§13)

| ID | Prioritas | Kebutuhan | Status |
|---|---|---|---|
| K1 | M | Responsif mulai 320 px; viewport benar; portrait/landscape; safe area; target sentuh ≥ 44×44 px | Belum ada (Breeze default) |
| K2 | M | Tanpa fungsi yang hanya lewat hover; konfirmasi eksplisit untuk aksi destruktif (`approve`, `reject`, `interrupt`, `stop_session`) | Belum ada |
| K3 | M | Terminal di layar kecil: font monospace terbaca, tombol salin, "jump to latest", kontrol auto-scroll | Belum ada |
| K4 | M | Input tidak tertutup keyboard virtual; tidak memicu zoom otomatis iOS | Belum ada |
| K5 | S | Indikator koneksi; draf instruksi tersimpan saat sinyal putus; retry dengan backoff; resume real-time berbasis `sequence` | Belum ada |
| K6 | S | Hemat data dan baterai (transport Reverb, lihat ADR-004) | Sesuai rancangan |
| K7 | S | Aksesibilitas dasar (kontras, label, zoom teks, fokus, ARIA seperlunya) | Belum ada |
| K8 | C | PWA/Web Push (opsional, perlu persetujuan) | Opsional |

## 4. Kebutuhan Nonfungsional Terukur (§11)

Target awal (divalidasi lewat pengujian, boleh direvisi dengan alasan). **Semua angka di bawah adalah target, bukan hasil pengukuran. Hasil nyata akan dicatat di docs/PERFORMANCE.md pada Fase 17.**

| Kategori | Metrik | Target awal | Cara pengukuran |
|---|---|---|---|
| Latensi remote command | Klik dashboard → input diterima CLI | p95 ≤ 2 dtk | Instrumentasi `X-Request-Id` + timestamp di event `command.dispatched` vs `command.executing` |
| Latensi output | Output CLI → tampil di dashboard | p95 ≤ 2 dtk | Timestamp event `terminal_output` vs timestamp broadcast Reverb |
| Deteksi offline | Waktu menandai device offline | ≤ 3× interval heartbeat | Scheduler job + `last_heartbeat_at` (Fase 12) |
| Kehilangan event | Setelah reconnect | 0 | Uji: putus koneksi saat event mengalir, reconnect, bandingkan sequence |
| Duplikasi event/command | Setelah retry | 0 | Uji: kirim event batch dua kali (replay), lihat apakah duplikat |
| API baca | GET list/detail | p95 ≤ 300 ms | k6 load test (Fase 18) |
| Resource Bridge | CPU idle, memori | Diukur dari baseline | psutil di Bridge (Fase 8) |
| Pemulihan | Bridge crash/restart | State dan antrian pulih | Uji: kill bridge, restart, verify state (Fase 12) |
| Mobile: waktu muat | Dashboard di 4G/Slow 4G | LCP ≤ 2,5 dtk (target) | Lighthouse mobile (Fase 17) |
| Mobile: transfer awal | Dashboard | ≤ 500 KB terkompresi (target) | Lighthouse mobile (Fase 17) |
| Mobile: layar | Lebar 320 px | Tanpa scroll horizontal; target sentuh ≥ 44×44 px | DevTools 320 px + perangkat nyata (Fase 18) |
| Skalabilitas prototype | Device/session bersamaan | Ditetapkan saat perencanaan: **5 device / 10 session** | k6 (Fase 18) |

## 5. Kebutuhan Keamanan (ringkas, detail di docs/SECURITY.md - Fase 2)

Wajib: autentikasi/otorisasi, HTTPS, rate limiting, validasi input, proteksi SQLi/XSS/CSRF, CORS ketat, validasi kepemilikan, audit log, secret redaction, device revocation, command expiration, replay protection, header keamanan web (CSP, HSTS, X-Content-Type-Options).

## 6. Batasan (Constraint)

1. Bridge hanya membuat koneksi keluar (no inbound port di komputer pengguna).
2. Tidak ada eksekusi shell bebas dari browser; hanya adapter dan command yang diizinkan.
3. Bridge tidak berjalan sebagai root/administrator.
4. Terminal dan filesystem lokal tidak terbuka ke internet.
5. Bahasa: dokumentasi dan komunikasi Bahasa Indonesia; kode/tabel/endpoint Bahasa Inggris.

## 7. Non-Goals (§18)

Tidak dikembangkan: AI Coding Agent sendiri, model ML/LLM, engine code generation, pelatihan model, cloud IDE, orkestrasi agent terdistribusi kompleks, eksekusi command bebas dari browser, aplikasi native Android/iOS.

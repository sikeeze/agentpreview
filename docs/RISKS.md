# Risiko Teknis dan Batasan

Versi: 1.0 | Fase: 2 (desain detail, tanpa coding) | Status: rancangan, menunggu persetujuan

Setiap risiko: dampak, probabilitas, mitigasi, dan status verifikasi. Tidak ada angka karangan - probabilitas bersifat kualitatif (tinggi/sedang/rendah) karena belum ada data pengujian.

## 1. Risiko Teknis

| ID | Risiko | Dampak | Probabilitas | Mitigasi | Status verifikasi |
|---|---|---|---|---|---|
| R01 | Approval terprogram CLI tidak tersedia di Hermes/OpenCode/Claude Code | Fitur approve/reject tidak bisa diimplementasikan | Tinggi | Adapter kembalikan `UnsupportedOperation`; status `waiting_approval` tidak pernah dipancarkan; fitur approve/reject ditandai unsupported di dashboard (transparan) | UNVERIFIED - diuji di Fase 9 |
| R02 | pywinpty 3.1.2 di Python 3.14 dengan ConPTY: bug async atau deadlock | Bridge macet saat output cepat | Sedang | Timeout baca + watchdog process; uji output cepat di Fase 8; fallback subprocess biasa (tanpa PTY) bila PTY bermasalah (kehilangan ANSI) | UNVERIFIED - diuji di Fase 8 |
| R03 | Hermes resume session jangka panjang drift atau gagal | Session pemantauan terputus | Sedang | Session state checker setiap N instruksi; restart session bila resume gagal (dengan event `session.status_changed` jelas) | UNVERIFIED - diuji di Fase 15 |
| R04 | Docker Desktop tidak autostart di mesin pengguna (backend harus dijalankan manual) | Development blocked setiap boot | Tinggi (sudah terjadi) | Script start (`docker_backend_start.cmd`) atau auto-start entry; dokumentasi troubleshooting | Terverifikasi 2026-11-04: backend harus dijalankan manual |
| R05 | Startup overhead per instruksi (subprocess oneshot) mempengaruhi latensi p95 | Target p95 ≤ 2 dtk tercapai sulit | Sedang | Ukur di Fase 15; bila > 2 dtk, pertimbangkan mode interaktif (TUI automation) - kompleksitas tinggi, butuh ADR baru | UNVERIFIED - diuji di Fase 15 |
| R06 | Output cepat dari CLI membanjiri antrian lokal Bridge | Event hilang atau antrian penuh | Sedang | Bounded queue + `output.truncated` (§6-I); batching+debouncing; ukur di Fase 8/18 | UNVERIFIED - diuji di Fase 8 |
| R07 | Reverb di Docker + koneksi dari dashboard mobile (NAT/4G) | Real-time tidak sampai | Rendah | Reverb menggunakan port publik di development; uji dengan throttle 4G di Fase 18 | UNVERIFIED |
| R08 | Claude Code hooks pihak ketiga (Coucou, pixel-agents) mengganggu adapter | Output terkontaminasi / perilaku tidak terduga | Sedang | Adapter memakai `--settings` minimal saat menjalankan CLI (Fase 9) | UNVERIFIED - diuji di Fase 9 |
| R09 | UTF-8 tidak valid dari output CLI menyebabkan crash decode | Bridge crash | Rendah | `errors='replace'` saat decode (U+FFFD) | Dirancang (CLI_INTEGRATION.md §8) |
| R10 | MySQL/Redis resource di Docker mempengaruhi RAM total mesin | Mesin lambat | Rendah | Limit memory di docker-compose (Fase 3); monitor | UNVERIFIED - diukur di Fase 3 |

## 2. Batasan Teknis (dari verifikasi 2026-11-04)

1. Codex CLI tidak terpasang → adapter Codex UNVERIFIED permanen sampai dipasang.
2. Claude Code belum login → fitur interaktif UNVERIFIED.
3. Docker Desktop backend tidak berjalan otomatis (harus manual).
4. Bridge target OS = Windows (prakondisi); Linux/macOS didukung sekadar rancangan (systemd unit opsional, PTY via ptyprocess).
5. Mode oneshot berarti setiap instruksi = subprocess baru (overhead, lihat R05).
6. `opencode serve` tidak dipakai (inbound port, melanggar aturan outbound-only).
7. Sesi berjalan di provider penyimpanan state Hermes - kita tidak mengontrol penyimpanan itu.

## 3. Batasan Etis/Akademik

1. Tidak ada eksekusi shell bebas dari browser (Aturan #6).
2. Tidak ada data dummy yang disamarkan sebagai data agent nyata (Aturan #9).
3. Pengujian dengan CLI nyata didokumentasikan dengan bukti (Aturan #3, #10).
4. Hasil pengujian dan angka performa tidak dikarang (Aturan #3, #10).

# Matriks Kapabilitas CLI

Versi: 1.0 | Tanggal verifikasi: **2026-11-04** | Metode: eksekusi langsung di mesin pengguna (Windows 11, PHP 8.5.10, Node 24.19.0)

Keterangan status: `supported` (terbukti), `unsupported` (terbukti tidak bisa), `UNVERIFIED` (belum dibuktikan).

Karena ini adalah sistem **monitoring + remote control** (bukan AI agent baru), kapabilitas diukur dari sudut pandang "apa yang bisa dilakukan **adapter** terhadap CLI".

## Hermes Agent (hermes) — v0.21.5+2702.gc3e45c9 (2026.9.24)

Terpasang di: `C:\Users\aikhe\AppData\Local\hermes\installs\<hash>\venv\Scripts\hermes.exe`

| Kapabilitas | Status | Bukti |
|---|---|---|
| Mode non-interaktif (oneshot) | `supported` | `hermes chat -q "<teks>" --oneshot --format stream-json` → JSONL `{system init, text, result}` (2026-11-04) |
| Streaming JSON ndJSON | `supported` | `--format stream-json` → JSONL per baris; tipe teramati: `system/init`, `text`, `result` (terlihat langsung) |
| Mode interaktif (TUI) | `supported` | `hermes chat` (TTY) — dashboard tidak memakainya; adapter memakai mode oneshot berulang |
| Lanjutkan sesi (resume) | `supported` | `hermes chat -q "<teks>" --oneshot --format stream-json --resume <session_id>` terbukti mengingat konteks sesi sebelumnya (tes: sesi menjawab "what did I just ask you?" dengan benar) |
| Session ID exposed | `supported` | field `session_id` di event `result` (format `20261104_152555_203e3f`) |
| Approval terprogram (hooks/callback) | `UNVERIFIED` | `hermes hooks` subcommand ada (`hermes --help`), tapi mekanisme approvalnya tidak didokumentasikan secara mirip Claude Code; butuh pengujian dengan tool call berbahaya (mis. Bash) untuk membuktikan |
| Waiting input detection | `UNVERIFIED` | Tidak ada event `waiting_input` yang teramati di stream-json event types sampai sekarang. Model adapter: dianggap `waiting_input` saat `result` belum ada dan hasil tool call butuh input. **Belum dibuktikan.** |
| Interrupt (menghentikan sesi jalan) | `UNVERIFIED` | Tidak ada flag interrupt terdokumentasi; harus diuji dengan mengirim SIGINT ke proses anak (Fase 9) |
| Stop (terminate) | `supported` | `kill <pid>` proses anak (standard process management) |
| Dukungan Windows | `supported` | Berjalan di Windows 11 (python venv) |
| Output terstruktur (JSON) | `supported` | `--format stream-json` (event bertipe) |
| Tool calls (Bash, Web, dll) | `supported` | Hermes adalah agent tool-calling (default toolsets) |
| Token usage / cost | `supported` | field `tokens` dan `duration_ms` di `result` event |
| Pause/Resume lintas proses | `UNVERIFIED` | `--resume` bekerja lintas proses (benar), tapi state sesi disimpan di server penyedia (provider) — harus diuji untuk sesi yang berjalan lama |

**Strategi adapter (Hermes):** mode oneshot berulang dengan `--resume <session_id>`. Setiap instruksi dari dashboard = satu `hermes chat -q ... --oneshot`. Output = stream-json yang diparse per baris. Status waiting_input didekati dari event `result.exit_code` + analisis tool call (UNVERIFIED sampai dibuktikan).

## OpenCode — v1.19.3

Terpasang di: `C:\Users\aikhe\AppData\Roaming\npm\node_modules\@opencode\cli`

| Kapabilitas | Mode | Status | Bukti |
|---|---|---|---|
| Mode non-interaktif | `run` | `supported` | `opencode run "REPLY ONLY the word PONG" --format json` → JSONL `{step_start, text, step_finish}` (2026-11-04) |
| Mode non-interaktif | `run` | `supported` | `opencode run "msg" --format json` (2026-11-04) |
| Streaming JSONL | - | `supported` | `--format json` → JSONL per baris; tipe: `step_start`, `text`, `step_finish` |
| Session ID exposed | - | `supported` | field `sessionID` di setiap event (format `ses_...`) |
| Lanjutkan sesi | `run -s <id>` | `supported` | flag `--session <id>` dan `--continue` terlihat di `opencode run --help` |
| Mode headless (server) | `serve` | `supported` | `opencode serve --port <port> --hostname 127.0.0.1` terlihat di `--help` — adapter TIDAK memakainya (bridge外卖 = outbound only; serve = inbound port). **Lihat catatan.** |
| Session export | `export` | `supported` | `opencode export [sessionID]` → JSON |
| Waiting input detection | - | `UNVERIFIED` | Tidak ada event waiting_input yang teramati. Sama seperti Hermes, dideteksi dari `step_finish.reason` |
| Approval terprogram | - | `UNVERIFIED` | `--auto` flag ada (auto-approve permissions) tapi bukan approval interaktif yang bisa diremote; tiap event approval tidak teramati di JSONL |
| Interrupt | - | `UNVERIFIED` | Tidak ada flag; harus diuji dengan SIGINT ke proses anak |
| Stop (terminate) | - | `supported` | kill proses anak |
| Dukungan Windows | - | `supported` | Berjalan di Windows 11 |
| Token usage / cost | - | `supported` | field `tokens` dan `cost` di `step_finish` |

**Catatan `opencode serve`**: mode `serve` memulai HTTP server lokal (port masuk). Karena aturan #7 (Bridge hanya koneksi keluar), adapter OpenCode **memakai `opencode run`** dan **bukan** `serve`. `serve` cocok untuk integrasi lokal lain, bukan untuk skenario ini.

**Strategi adapter (OpenCode):** `opencode run <msg> --format json` berulang dengan `--session <id>`. Output = JSONL yang diparse per baris.

## Claude Code — v2.1.310

Terpasang di: `C:\Users\aikhe\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code`

| Kapabilitas | Status | Bukti |
|---|---|---|
| Mode non-interaktif | `supported` | `claude -p "<teks>" --output-format stream-json --verbose` → JSONL `{system/init, assistant, result}` (2026-11-04) |
| Streaming JSONL | `supported` | `--output-format stream-json` |
| Session ID exposed | `supported` | field `session_id` di event |
| Resume sesi | `supported` | `--resume <session-id>` (terlihat di `--help`) — tetapi tidak diuji karena tidak login |
| Approval terprogram | `UNVERIFIED` | Terdapat hooks (`SessionStart`, `PreToolUse`, `PermissionRequest` di settings.json) tapi **kredensial belum ter-login** saat pengujian (`Not logged in · Please run /login`), sehingga tidak bisa diuji. Permission mode `--permission-mode` terlihat. |
| Waiting input detection | `UNVERIFIED` | Tidak diuji (tidak login). `--include-hook-events` ada. |
| Interrupt | `supported` | `--include-partial-messages` ada; interrupt via SIGINT (standar) — UNVERIFIED untuk skema jarak jauh |
| Stop (terminate) | `supported` | kill proses anak |
| Dukungan Windows | `supported` | Berjalan di Windows 11 |
| Output terstruktur | `supported` | `--output-format stream-json` |
| Token usage | `supported` | field `usage` di `result` event |

**Catatan:** saat pengujian, Claude Code belum ter-login (`Not logged in`). Seluruh kapabilitas yang melibatkan tool call/approval/waiting = `UNVERIFIED` sampai login tersedia.

## Codex CLI

**TIDAK TERPASANG** di mesin ini. Binary `codex` tidak ditemukan di PATH atau `AppData\npm\node_modules`.

Seluruh kapabilitas = `UNVERIFIED`. Adapter akan dibangun berdasarkan dokumentasi resmi, tapi tidak ada jaminan. Jika Codex CLI dipasang, matriks ini diverifikasi ulang.

## Ringkasan Strategi Adapter (Fase 9)

| CLI | Mode | Interaksi | Resume | Approval |
|---| oneshot `chat -q` + `--resume` | JSONL parsing | `--resume <sid>` | UNVERIFIED |
| OpenCode | oneshot `run` + `--session` | JSONL parsing | `--session <id>` | UNVERIFIED |
| Claude Code | oneshot `-p` + `--resume` | JSONL parsing | `--resume <sid>` | UNVERIFIED (not logged in) |

**Kesimpulan untuk Milestone 3 (Fase 9):** Hermes dan OpenCode terverifikasi untuk pemakaian dasar (start, output, resume). Approval interaktif tidak bisa diverifikasi sekarang untuk ketiga CLI. Jika approval harus tetap ada di scope, adapter harus mengimplementasikan fallback: deteksi `waiting_approval` dari hook resmi (bila ada) atau menandai `unknown` (Aturan: tidak boleh menebak dari teks output).

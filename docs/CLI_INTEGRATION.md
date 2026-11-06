# Strategi Integrasi CLI

Versi: 1.0 | Fase: 2 (desain detail, tanpa coding) | Status: rancangan, menunggu persetujuan
Matriks kapabilitas: CLI_CAPABILITY_MATRIX.md. Interface adapter: SYSTEM_ARCHITECTURE.md §4.

## 1. Filosofi Umum

Setiap CLI dijalankan sebagai subprocess dengan PTY (ConPTY/pywinpty di Windows). Bridge menulis ke stdin dan membaca stdout+stderr. Status ditentukan dari event resmi CLI (bila tersedia); bila tidak tersedia, status = `unknown` (Aturan §5.3: tidak boleh menebak dari teks output).

**Tidak ada kernel-mode driver, tidak ada injection ke proses CLI, tidak ada DLL hook.** Semua interaksi melalui stdin/stdout yang sudah disediakan CLI.

## 2. Adapter Interface (Python, abc.ABC)

```python
class BaseAdapter(abc.ABC):
    name: str  # 'hermes' | 'opencode' | 'claude_code'

    @abc.abstractmethod
    async def validate_configuration(self) -> None: ...

    @abc.abstractmethod
    async def detect_version(self) -> str: ...

    @abc.abstractmethod
    async def capabilities(self) -> AdapterCapabilities: ...

    @abc.abstractmethod
    async def start(self, session_id: str, project_path: str) -> None: ...

    @abc.abstractmethod
    async def write_input(self, text: str) -> None: ...

    @abc.abstractmethod
    async def send_approval(self, approval_request_id: str, approved: bool) -> None: ...

    @abc.abstractmethod
    async def interrupt(self) -> None: ...

    @abc.abstractmethod
    async def stop(self) -> None: ...

    @abc.abstractmethod
    async def get_status(self) -> SessionStatus: ...

    @abc.abstractmethod
    async def collect_output(self) -> AsyncIterator[OutputChunk]: ...
```

`AdapterCapabilities` = dataclass boolean flags:
`interactive_mode`, `headless_mode`, `structured_output`, `waiting_input_event`, `waiting_approval_event`, `approval_api`, `interrupt`, `resume_session`, `windows_support`.

Fungsi yang tidak didukung mengembalikan `UnsupportedOperation`.

## 3. Hermes Agent

**Binary:** `C:\Users\aikhe\AppData\Local\hermes\installs\<hash>\venv\Scripts\hermes.exe`
**Versi terverifikasi:** 0.21.5+2702.gc3e45c9 (2026-11-04)

**Command yang dipakai:**
```
hermes chat -q "<instruction>" --oneshot --format stream-json [--resume <session_id>] [--in <project_path>]
```

**Parsing output:** JSONL per baris. Tipe event teramati:
- `{"type": "system", "subtype": "init", "session_id": "...", ...}`
- `{"type": "text", "text": "...", ...}`
- `{"type": "result", "session_id": "...", "exit_code": N, "text": "...", "tokens": {...}, "duration_ms": N}`

**Session lifecycle:**
- `start()`: jalankan `hermes chat` pertama dengan instruction kosong? **Tidak.** Adapter menyimpan session_id dari event `result` pertama. Session dimulai saat command `send_instruction` pertama tiba.
- `write_input()`: jalankan subprocess oneshot baru dengan `--resume <session_id>` dan instruction = text.
- `resume`: terverifikasi mengingat konteks (ADR-001 bukti).
- `stop()`: kill subprocess. Jika sedang berjalan, kirim SIGINT dulu (Windows:_CTRL_C_EVENT via ConPTY), tunggu 3 detik, lalu kill.
- `send_approval()`: **UnsupportedOperation** kecuali bisa dibuktikan (UNVERIFIED).
- `get_status()`:
  - subprocess jalan + belum `result` → `running`
  - `result.exit_code == 0` → `completed`
  - `result.exit_code != 0` → `failed`
  - tidak bisa menentukan → `unknown`

**Keterbatasan nyata:**
1. Setiap instruksi = subprocess baru → startup overhead ~1-3 detik (estimasi, tidak diukur). Mitigasi: tidak ada untuk mode oneshot; catat di PERFORMANCE.md saat Fase 17.
2. Output partial (tool call previews) mungkin tidak muncul di mode oneshot. Mitigasi: pantau dokumen Hermes; uji ulang.
3. Approval: tidak ada event resmi. `send_approval` → `UnsupportedOperation` + status `waiting_approval` tidak pernah dipancarkan adapter Hermes (kecuali dibuktikan).

## 4. OpenCode

**Binary:** `C:\Users\aikhe\AppData\Roaming\npm\node_modules\@opencode\cli`
**Versi terverifikasi:** 1.19.3 (2026-11-04)

**Command yang dipakai:**
```
opencode run "<instruction>" --format json [--session <session_id>] [--dir <project_path>]
```

**Parsing output:** JSONL per baris. Tipe event teramati:
- `{"type": "step_start", "sessionID": "ses_...", "part": {...}}`
- `{"type": "text", "sessionID": "ses_...", "part": {"type": "text", "text": "..."}}`
- `{"type": "step_finish", "sessionID": "ses_...", "part": {"reason": "stop", "tokens": {...}, "cost": N}}`

**Session lifecycle:**
- `start()`: tidak menjalankan subprocess langsung; menunggu instruction pertama (mirip Hermes).
- `write_input()`: subprocess `opencode run` baru dengan `--session <session_id>`.
- `stop()`: SIGINT/kill sama seperti Hermes.
- `send_approval()`: **UnsupportedOperation** (UNVERIFIED).
- `get_status()`:
  - subprocess jalan → `running`
  - `step_finish.reason == "stop"` → `completed`
  - error / non-zero exit → `failed`
  - tidak bisa menentukan → `unknown`

**Keterbatasan nyata:**
1. `opencode serve` (headless HTTP server) **tidak dipakai** karena aturan outbound-only (Aturan #7) - serve = inbound port.
2. Approval: `--auto` flag ada tapi bukan approval interaktif yang bisa diremote.
3. Output partial: adapter membaca `part.text` dari event `text`.

## 5. Claude Code

**Binary:** `C:\Users\aikhe\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code`
**Versi terverifikasi:** 2.1.310 (2026-11-04), **belum login**

**Command yang dipakai:**
```
claude -p "<instruction>" --output-format stream-json --verbose [--resume <session-id>]
```

**Tidak memakai** `--dangerously-skip-permissions` (melanggar spirit §10 remote control: operasi berisiko butuh persetujuan eksplisit).

**Parsing output:** JSONL. Tipe teramati: `system/init`, `assistant` (message content), `result` (usage + stop_reason).

**Session lifecycle:**
- `start()`: sama (menunggu instruction pertama).
- `write_input()`: subprocess `-p` baru + `--resume <session-id>`.
- `stop()`: SIGINT/kill.
- `send_approval()`: hooks `PreToolUse`/`PermissionRequest` ada di settings, tapi **belum diverifikasi** karena belum login. Status UNVERIFIED.
- `get_status()`:
  - subprocess jalan → `running`
  - `result.stop_reason == "stop_sequence"` dan tidak error → `completed`
  - `result.is_error` → `failed`
  - tidak bisa menentukan → `unknown`

**Keterbatasan nyata:**
1. **Belum login** → seluruh fitur interaktif UNVERIFIED.
2. Hooks pihak ketiga (Coucou, pixel-agents) terpasang di settings.json pengguna → bisa mengganggu pengujian. Mitigasi: adapter memakai `--settings` minimal saat menjalankan (Fase 9).
3. `--permission-mode` perlu diuji setelah login.

## 6. Codex CLI

**Tidak terpasang.** Adapter dibangun berdasarkan dokumentasi resmi, seluruh kapabilitas `UNVERIFIED`. Jika dipasang: `codex exec` (non-interactive) sebagai kandidat, verifikasi ulang matriks.

## 7. PTY dan Windows

- pywinpty 3.1.2 (ConPTY) untuk subprocess dengan PTY.
- Resize PTY: event resize dari dashboard → `set_size(rows, cols)`.
- ANSI: dipertahankan (ADR-009).
- UTF-8 tidak valid: ganti dengan U+FFFD (replacement character) di Bridge.
- CTRL_C_EVENT: ConPTY mengirim sinyal ke process group.

## 8. Aspek Cipher / Encoding

- Output CLI diasumsikan UTF-8; bila tidak valid, fallback `errors='replace'` (pencegah crash, bukan kebocoran data).
- Output dibaca sebagai bytes dari PTY, di-decode, di-chunk ≤ 32 KiB (ADR-012).
- Sequence per chunk: monotonic per session (lihat ERD `terminal_logs.sequence`).

## 9. Deteksi waiting_input / waiting_approval (PENTING)

Sesuai §5.3: **tidak boleh ditebak dari kecocokan teks output**. Implementasi:
- Bila CLI memancarkan event resmi (hook/callback) → pakai.
- Bila tidak → adapter **tidak pernah** memancarkan `waiting_input`/`waiting_approval`. Status tetap `running`/`unknown`.
- Pengecualian: `waiting_input` bisa disimpulkan secara sah bila CLI memblokir stdin dan adapter mendeteksi via PTY drain timeout (bukan teks). Estimasi: unreliable → tidak dipakai di prototype.

## 10. Ringkasan Strategi

| CLI | Command | Resume | Approval | Interrupt | Status detection |
|---|---|---|---|---|---|
| Hermes | `chat -q --oneshot --format stream-json` | `--resume <sid>` | UnsupportedOperation | SIGINT via ConPTY | `result.exit_code` |
| OpenCode | `run --format json` | `--session <id>` | UnsupportedOperation | SIGINT via ConPTY | `step_finish.reason` |
| Claude Code | `-p --output-format stream-json --verbose` | `--resume <sid>` | UNVERIFIED | SIGINT via ConPTY | `result.is_error` |
| Codex | (dokumentasi) | UNVERIFIED | UNVERIFIED | UNVERIFIED | UNVERIFIED |

# Keamanan (Security)

Versi: 1.0 | Fase: 2 (desain detail, tanpa coding) | Status: rancangan, menunggu persetujuan
Implementasi dan verifikasi terjadi di Fase 5, 6, 13, 16. Threat model ringkas ada di THREAT_MODEL.md.

## 1. Autentikasi

### 1.1 Pengguna (dashboard)
- Laravel Sanctum: cookie session (SPA) + personal access token (opsional).
- Hashing: bcrypt (default Laravel).
- Rate limit login: 5/menit per IP + 10/menit per akun.
- Proteksi brute force: throttle + lockout sementara.
- Cookie: `Secure`, `HttpOnly`, `SameSite=Lax` (production HTTPS).
- Logout semua perangkat + daftar sesi aktif (modul A5).

### 1.2 Bridge (device)
- Token perangkat: string acak kuat (32 byte), disimpan **hanya sebagai hash** (Argon2id).
- Scope: hanya `/bridge/*` (middleware `bridge.auth`).
- HMAC atas canonical request:
  `HMAC-SHA256(device_secret, method + "\n" + path + "\n" + timestamp + "\n" + nonce + "\n" + sha256(body))`
- Header: `X-Bridge-Device`, `X-Bridge-Timestamp`, `X-Bridge-Nonce`, `X-Bridge-Signature`.
- Toleransi clock skew: ±300 detik. Di luar itu = 401.
- Nonce disimpan di Redis dengan TTL = 2x skew window; nonce sama = 401 (replay).
- Rotasi: token baru menggantikan yang lama; revokasi berlaku segera (flag `revoked_at`).
- Token ditampilkan sekali saat pairing/rotate.

## 2. Otorisasi

- Semua resource milik pengguna: policy per model (`DevicePolicy`, `ProjectPolicy`, `AgentSessionPolicy`, `RemoteCommandPolicy`).
- Bridge hanya mengakses resource milik device yang ter autentikasi.
- Tidak ada endpoint admin (single-user prototype; RBAC = opsional §6-A).

## 3. Validasi Input

- Semua endpoint API: Form Request + aturan eksplisit.
- Instruksi remote: dibatasi ukuran (8192 byte) dan tipe command di-allowlist; **data, bukan shell**.
- Payload event: JSON object, maks 32 KiB per event (ADR-012); body batch maks 2 MiB.
- Path project: normalisasi `realpath`, tolak `..` dan symlink keluar allowlist root (di Bridge).

## 4. Proteksi

- SQLi: Eloquent + binding parameter (tidak ada raw query tanpa binding).
- XSS: Blade escape default; terminal view di-escape + CSP; tidak ada raw HTML injection.
- CSRF: token Breeze + SameSite cookie; endpoint API bridge memakai HMAC (tidak butuh CSRF).
- CORS ketat: hanya origin dashboard.
- Rate limiting: per endpoint + per identitas (akun/device), bukan hanya IP.
- Header keamanan: CSP, HSTS, X-Content-Type-Options, X-Frame-Options, Referrer-Policy.

## 5. Secret dan Privasi

- Redaksi secret berbasis pola + salt di Bridge dan diulang di server (ADR-010).
- Token/secret tidak pernah di-log; log JSON terstruktur tanpa secret.
- Retensi minimum: retention job hapus event/log > RETENTION_DAYS (default 30 saat development).
- Hak hapus data: delete account + cascade data session.
- UU PDP: informed consent saat registrasi (data pribadi pengguna diproses).

## 6. Audit Log

- Append-only, terpisah dari terminal output.
- Mencatat: login/pairing/revoke/rotate, command lifecycle, aksi destruktif.
- Field: user_id, device_id, action, context (JSON), request_id.

## 7. Command Security (risiko tertinggi)

- Hanya tipe command yang di-allowlist: `send_input`, `send_instruction`, `approve`, `reject`, `interrupt`, `stop_session`.
- Command expired ditolak di ack (409).
- Approval terikat `approval_request_id` spesifik.
- Bridge tidak berjalan sebagai root/administrator.
- Tidak ada endpoint shell bebas (Aturan #6).
- Re-auth atau konfirmasi eksplisit untuk `approve`, `stop_session`, revoke device (§10).
- Command dari perangkat tidak terautentikasi = 401.

## 8. Koneksi

- HTTPS wajib (production); HSTS.
- Bridge outbound-only (Aturan #7).
- Terminal dan filesystem lokal tidak terbuka ke internet.

## 9. Dependency

- Kunci versi dependency di `composer.json` dan `requirements.txt`.
- Audit: `composer audit` dan `pip-audit` di CI (Fase 19).

## 10. Akses Mobile

- Sesi/token berumur wajar (SESSION_LIFETIME=120 menit default).
- Re-auth/konfirmasi eksplisit untuk aksi destruktif.
- Token tidak disimpan di tempat rentan (localStorage untuk token sensitif = dilarang).
- Rate limit memperhitungkan identitas akun, bukan hanya IP.

## 11. Uji Keamanan (Fase 16 dan 18)

- Akses perangkat tidak sah.
- Akses lintas pengguna (T07).
- Token invalid, replay, nonce reuse, clock skew.
- Command injection, path traversal.
- Command expired/duplikat.
- Brute force kode pairing.
- Kebocoran secret di log.

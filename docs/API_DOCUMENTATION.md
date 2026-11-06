# API Documentation (Fase 5)

Tanggal: 2026-11-05 | Fase: 5 | Status: selesai, menunggu persetujuan

Dokumen ini mendokumentasikan endpoint yang **sudah diimplementasi** di Fase 5.
Spesifikasi lengkap (semua endpoint) ada di `docs/openapi.yaml`.

## Standar Umum (API_DESIGN §10)

### Prefix

Semua endpoint: `/api/v1/` (diatur via `routes/api.php`).

### Format Error Baku

```json
{
  "error": {
    "code": "not_found",
    "message": "Endpoint tidak ditemukan.",
    "details": null,
    "request_id": "f5f3ed08-57a9-412b-bdb8-be829853fc65"
  }
}
```

`code` adalah identifier snake_case stabil untuk konsumsi programatik.

| `code` | HTTP | Kapan |
|---|---|---|
| `not_acceptable` | 406 | Request tidak mengirim `Accept: application/json` |
| `validation_failed` | 422 | Validasi gagal; `details` berisi field error |
| `unauthenticated` | 401 | Session/token tidak valid |
| `not_found` | 404 | Endpoint/resource tidak ditemukan |
| `method_not_allowed` | 405 | HTTP method salah |
| `rate_limited` | 429 | Rate limit terlampaui |
| `idempotency_conflict` | 409 | Idempotency-Key dipakai ulang untuk payload berbeda |
| `http_error` | lainnya | HttpException umum |
| `server_error` | 500 | Kesalahan tak terduga |

### X-Request-Id

Setiap respons API membawa header `X-Request-Id`. Jika klien mengirim
`X-Request-Id` (UUID) pada request, nilai tersebut dipakai kembali;
 jika tidak, server generate UUID baru. Logger memakai nilai ini
(`Context::add('request_id')`).

### Accept: application/json

Middleware `EnsureJsonResponse` menolak request tanpa
`Accept: application/json` dengan 406. Mencegah respons HTML/Blade bocor ke API.

### Rate Limiting

- `POST /auth/login`: 5 request/menit per IP + 10/menit per akun (email)
  (API_DESIGN §1). Header `Retry-After` disertakan saat 429.

### ETag

Middleware `SetETag` memasang weak ETag (xxh64 dari body) pada GET 200.
Klien kirim `If-None-Match` untuk menerima 304.

### Idempotency-Key

Middleware `EnforceIdempotency` untuk operasi tulis dengan header
`Idempotency-Key` (maxLength 128):

1. Hash key disimpan di `idempotency_keys` (scope = method+path, TTL 24 jam).
2. Request kedua dengan key yang sama + payload yang sama → respons asli di-replay.
3. Request kedua dengan key yang sama + payload berbeda → `409 idempotency_conflict`.
4. Respons non-2xx tidak di-replay (error tetap error).

## Endpoint

### Auth (API_DESIGN §1)

Autentikasi memakai **cookie-based session Sanlarge** (Sanctum stateful).
Klien wajib menyimpan cookie `laravel-session` dari response login.

#### POST /api/v1/auth/login

```json
// request
{ "email": "test@example.com", "password": "..." }

// response 200
{ "data": { "id": "01a1a80b-...", "name": "Test User", "email": "test@example.com" } }
```

Error: 422 (validasi), 422 (kredensial salah, field `email`), 429 (rate limit).

#### POST /api/v1/auth/logout

Butuh cookie session. Response: `204 No Content`.

#### GET /api/v1/auth/me

Butuh cookie session. Response: sama dengan login.

### Operational (API_DESIGN §9)

#### GET /api/v1/health

Liveness probe. Stateless, tidak butuh auth/session.

```json
{ "status": "ok", "service": "agent-monitor-api", "time": "2026-11-04T20:14:06+00:00" }
```

#### GET /api/v1/health/ready

Readiness probe: cek database, Redis, Reverb. `200` jika semua siap, `503`
jika salah satu tidak siap.

```json
{
  "status": "ready",
  "checks": { "database": true, "redis": true, "reverb": true },
  "time": "2026-11-04T20:14:06+00:00"
}
```

## Hal Teknis Penting (Fase 5)

### RateLimiter::for() tidak boleh di withExceptions

Mendaftarkan `RateLimiter::for(...)` dalam `withExceptions()` di
`bootstrap/app.php` menyebabkan error `Target class [cache.store] does not exist`
saat bootstrap (Laravel 13.40 + PHP 8.5). Solusi: daftarkan di
`AppServiceProvider::boot()` (file `app/Providers/AppServiceProvider.php`).

### Signature callback renderable

`$exceptions->renderable()` callback signature: `function (\Throwable $e, Request $request)`
(urutan exception dulu, request kedua). Jika tertukar, callback tidak pernah cocok.

### StartSession untuk auth routes

Endpoint auth (`/auth/*`) memakai cookie-based session (Sanctum stateful),
sehingga middleware `StartSession` disisipkan eksplisit di route group.
Endpoint operational (`/health`) tetap stateless.

## Verifikasi (2026-11-05)

- `php artisan test`: 25/25 PASSED, 61 assertions
- `vendor/bin/pint --dirty --format agent`: PASS (setelah fixed)
- Manual via `php artisan serve` + curl:
  - `GET /health` → 200 + `ETag` header
  - `GET /health` dengan `If-None-Match` → 304
  - `GET /health/ready` → 200 (database, redis, reverb semua true)
  - `POST /auth/login` (valid) → 200 + cookie
  - `GET /auth/me` (dengan cookie) → 200
  - `POST /auth/logout` → 204
  - `GET /auth/me` (setelah logout) → 401
  - `POST /auth/login` (kredensial salah) → 422 validation_failed
  - 7x `POST /auth/login` (email salah) → 429 mulai request ke-4 (5/menit per IP)
  - `GET /api/v1/nonexistent` → 404 format baku
  - `PUT /api/v1/health` → 405 format baku
  - Non-JSON request → 406 format baku

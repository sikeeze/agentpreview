# Setup & Infra (Fase 3)

Tanggal: 2026-11-04 | Fase: 3 (infra fondasi) | Status: selesai, menunggu persetujuan

## Stack terverifikasi

| Komponen | Versi | Cara verifikasi |
|---|---|---|
| PHP | 8.5.10 | `php -v` |
| Laravel Framework | 13.40.0 | `composer show --direct` |
| Laravel Sanctum | 4.3.3 | `composer show --direct` |
| Laravel Reverb | 1.12.0 | `composer show --direct` |
| Laravel Breeze | 2.4.2 | `composer show --direct` |
| Pest | 5.3.5 | `composer show --direct` |
| Pint | (vendor/bin/pint) | `vendor/bin/pint --dirty --format agent` |
| MariaDB | 10.4.32 (XAMPP, native) | `mysql -u root -e "SELECT VERSION()"` |
| Redis | 7-alpine (Docker) | `Cache::store("redis")->put/get` via tinker |
| Reverb | 1.12.0 (Docker, php:8.4 + pcntl + phpredis) | `docker logs agentmonitor-reverb` → "Starting server on 0.0.0.0:8080" |
| phpredis | 6.3.0 | `php -i \| grep "Redis Version"` |

## Hal penting: MySQL memakai MariaDB XAMPP (bukan Docker)

Mesin ini sudah menjalankan MariaDB 10.4.32 (XAMPP) di port 3306. Karena itu:
- Service `mysql` di `docker-compose.yml` **diberi profile `mysql`** (tidak dijalankan default) dan kalau dipakai, dipetakan ke **port 3307** supaya tidak bentrok.
- Aplikasi Laravel konek langsung ke `127.0.0.1:3306` (lihat `.env`: `DB_HOST=127.0.0.1`, `DB_DATABASE=agentmonitor`, `DB_USERNAME=agentmonitor`).
- Database `agentmonitor` dan user `agentmonitor` dibuat via `mysql -u root`.

Konsekuensi: ini menyimpang dari ADR-002 (MySQL via Docker) untuk development. Alasannya konflik port dengan XAMPP yang sudah ada — menjalankan MySQL di port lain (3307) atau mematikan XAMPP sama-sama mengganggu environment yang sudah berfungsi. **Keputusan ini dicatat sebagai penyimpangan terdokumentasi, bukan mengubah ADR-002**: deployment final tetap menggunakan MySQL di Docker (atau server database terpisah) sesuai ADR-002.

Catatan: MariaDB 10.4 vs MySQL 8 — Laravel mendukung MariaDB sepenuhnya. Ekstensi `json` column dan functional index yang dipakai di Fase 4 akan diverifikasi saat migration dibuat. Jika ada ketidakcocokan di Fase 4, opsinya: (a) gunakan MySQL Docker di port 3307, (b) upgrade MariaDB.

## Hal penting: Reverb butuh pcntl + phpredis

Image `php:8.4-cli` default tidak memiliki ekstensi `pcntl` (signal handling Reverb) maupun `phpredis` (REDIS_CLIENT=phpredis). Karena itu dibuat `docker/reverb.Dockerfile` kecil yang meng-compile keduanya. Build memakan ~2-3 menit.

Awalnya dicoba `php:8.3-cli` tetapi dependensi Laravel 13 mensyaratkan PHP >= 8.4.1 (platform_check composer). Lalu `php:8.4-cli` gagal di `SIGINT` constant (pcntl hilang), lalu gagal di `Class "Redis" not found` (phpredis hilang).

## Cara menjalankan (development)

```sh
# 1. Start Docker backend + container redis & reverb
scripts\start-docker.bat

# 2. Buka aplikasi (terminal terpisah)
php artisan serve

# 3. Queue worker (terminal terpisah, mulai Fase 5)
php artisan queue:work

# 4. Scheduler (terminal terpisah, mulai Fase 12)
php artisan schedule:run   # atau via Windows Task Scheduler
```

## Pengujian riil (Fase 3)

- `php artisan migrate --force` → sukses (3 migration default Breeze: users, cache, jobs)
- `php artisan test` → 25/25 PASSED, 61 assertions
- `vendor/bin/pint --dirty --format agent` → PASSED (tidak ada perubahan format)
- `composer audit` → "No security vulnerability advisories found"
- Redis: write/read key `phase03_test` via tinker → OK
- Reverb: server mendengarkan di 0.0.0.0:8080; port 8080 LISTENING (netstat); config `reverb.hostname=127.0.0.1`

## Catatan environment

- Docker Desktop 29.6.2 backend **harus dijalankan manual** di mesin ini (RISKS.md R04). Script `scripts/start-docker.bat` mengotomatiskannya.
- `php artisan config:cache` di-enabled dulu untuk menguji koneksi env, lalu `config:clear` karena phpunit.xml override env test butuh env segar (419 CSRF errors saat testing dengan cached config).
- `docker compose up` awalnya membuat container mysql & reverb dalam status "Created" (mysql gagal start: port 3306 dipakai XAMPP). Container itu sudah dihapus.

# Threat Model (STRIDE) - Ringkasan

Versi: 1.0 | Fase: 1 (analisis, tanpa coding) | Status: rancangan, menunggu persetujuan
Detail lengkap + status verifikasi akan ditulis di `docs/SECURITY.md` pada **Fase 16** (hardening). Model ini menentukan desain agar mitigasi dibangun sejak awal.

## Aset

1. Kredensial pengguna (session cookie, API token).
2. Token perangkat (bridge identity).
3. Output CLI (bisa berisi kode dan **secret** pengguna).
4. Command queue (remote control = risiko tertinggi).
5. File lokal pengguna (via allowlist root project).

## STRIDE

| ID | Ancaman | Kategori | Dampak | Mitigasi | Status verifikasi |
|---|---|---|---|---|---|
| T01 | Token bridge dicuri dan dipakai menyerang /bridge/* | Spoofing | Kontrol penuh perangkat | HMAC atas canonical request + nonce + clock skew; rotasi dan revokasi segera; token hanya hash | Fase 16 |
| T02 | Brute force kode pairing | Spoofing | Perangkat tidak sah dipasangkan | Kode acak kuat, sekali pakai, TTL 10 menit, max 5 percobaan, semua percobaan tercatat | Fase 6 |
| T03 | Replay request bridge | Repudiation | Eksekusi command duplikat | Nonce disimpan di Redis; tolak nonce sama; toleransi clock skew | Fase 16 |
| T04 | Injection instruksi shell via command | Tampering | Eksekusi shell bebas | Instruksi = data ke adapter, bukan shell; allowlist command type; batas ukuran dan karakter | Fase 13 |
| T05 | Path traversal ke file di luar project | Information disclosure | Kebocoran file lokal | Allowlist root + realpath + tolak `..` dan symlink keluar | Fase 16 |
| T06 | Secret muncul di output terminal | Information disclosure | Kebocoran API key/password | Redaksi pola di bridge + diulang di server (ADR-010) | Fase 10 |
| T07 | User A mengakses resource user B | Elevation of privilege | Akses lintas pengguna | Otorisasi kepemilikan di setiap endpoint; policy test | Fase 5/16 |
| T08 | CSRF pada endpoint web | Tampering | Aksi tidak sah | CSRF token Breeze; SameSite cookie | Fase 5 |
| T09 | XSS di terminal view | Tampering | Eksekusi script di dashboard | Escape output terminal; CSP ketat; tidak ada raw HTML injection | Fase 11 |
| T10 | Denial of service pada /bridge/events | DoS | Event pipeline macet | Rate limit per device; body ≤ 2 MiB; batch insert | Fase 10 |
| T11 | Command expired masih dieksekusi | Tampering | Eksekusi tidak diinginkan | TTL + status expiry sebelum ack; ack menolak command expired | Fase 13 |
| T12 | Bridge menyamar sebagai device lain | Spoofing | Eksekusi command device lain | device_id terikat ke token (HMAC signing key per device) | Fase 16 |
| T13 | Kebocoran data pada level transport | Information disclosure | Intip isi event/command | HTTPS wajib; HSTS | Fase 16 |
| T14 | Session cookie dicuri di jaringan publik | Spoofing | Pembajakan dashboard | Secure + HttpOnly + SameSite cookie; re-auth untuk approve/stop | Fase 16 |
| T15 | Audit log dimanipulasi | Repudiation | Tidak ada pertanggungjawaban | Append-only audit log; terpisah dari terminal output | Fase 5 |
| T16 | Data sensitif disimpan tanpa perlindungan | Information disclosure | Kebocoran data saat DB bocor | Enkripsi data sensitif saat disimpan sesuai kebutuhan; retensi minimum; hak hapus data | Fase 16 |

## Batasan Privasi (UU PDP)

Output agent bisa memuat kode dan secret pengguna. Sistem ini:
- Memproses data pribadi pengguna (email, aktivitas agent) - perlu informed consent saat registrasi.
- Retensi minimum (retention job default 30 hari, dapat dikonfigurasi).
- Hak hapus data (delete account + cascade data session).
- Tidak menyimpan secret dalam bentuk plain (token hanya hash).

Catatan: prototype skripsi = single-user. Risiko lintas-pengguna (T07) tetap diantisipasi karena sistem multi-user secara desain.

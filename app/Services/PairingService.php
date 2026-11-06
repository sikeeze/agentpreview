<?php

namespace App\Services;

use App\Models\AuditLog;
use App\Models\Device;
use App\Models\DeviceToken;
use App\Models\PairingCode;
use Illuminate\Database\Eloquent\ModelNotFoundException;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Str;
use Random\RandomException;

/**
 * Pairing flow (API_DESIGN §2, ADR-006 pairing code TTL 10 menit).
 *
 * Code plain hanya ditampilkan sekali saat dibuat; disimpan sebagai hash
 * sha256 (code pendek + perlu lookup cepat, jadi bukan password_hash).
 */
class PairingService
{
    private const CODE_LENGTH = 8;

    private const CODE_TTL_MINUTES = 10;

    private const MAX_ATTEMPTS = 5;

    private const TOKEN_LENGTH = 40;

    public function createCode(string $userId): array
    {
        $plain = $this->generateCode();
        $pairing = PairingCode::create([
            'user_id' => $userId,
            'code_hash' => hash('sha256', $plain),
            'expires_at' => now()->addMinutes(self::CODE_TTL_MINUTES),
        ]);

        return [
            'pairing_code_id' => $pairing->id,
            'code' => $plain,
            'expires_at' => $pairing->expires_at->toIso8601String(),
        ];
    }

    /**
     * Pertukarkan code menjadi device + token.
     *
     * @return array{device: Device, token: string, expires_at: string}
     *
     * @throws ModelNotFoundException|PairingException|RandomException
     */
    public function pair(string $code, string $deviceName, string $os, ?string $bridgeVersion): array
    {
        $hash = hash('sha256', $code);

        return DB::transaction(function () use ($hash, $deviceName, $os, $bridgeVersion) {
            $pairing = PairingCode::where('code_hash', $hash)
                ->lockForUpdate()
                ->firstOrFail();

            if ($pairing->used_at !== null) {
                throw new PairingException('pairing_code_used', 'Kode pairing sudah dipakai.', 410);
            }

            if ($pairing->expires_at < now()) {
                throw new PairingException('pairing_code_expired', 'Kode pairing sudah kedaluwarsa.', 410);
            }

            $pairing->increment('attempts');
            $pairing->refresh();

            if ($pairing->attempts > self::MAX_ATTEMPTS) {
                $this->audit($pairing, 'pair.attempts_exceeded');
                throw new PairingException('pairing_too_many_attempts', 'Terlalu banyak percobaan kode pairing.', 429);
            }

            $plainToken = $this->generateToken();
            $expiresAt = now()->addDays(30);

            $device = Device::create([
                'user_id' => $pairing->user_id,
                'name' => $deviceName,
                'os' => $os,
                'bridge_version' => $bridgeVersion,
                'is_online' => false,
            ]);

            DeviceToken::create([
                'device_id' => $device->id,
                'token_hash' => hash('sha256', $plainToken),
                'issued_at' => now(),
                'expires_at' => $expiresAt,
            ]);

            $pairing->update([
                'device_id' => $device->id,
                'used_at' => now(),
            ]);

            $this->audit($pairing, 'pair.success');

            return [
                'device' => $device,
                'token' => $plainToken,
                'expires_at' => $expiresAt->toIso8601String(),
            ];
        });
    }

    /**
     * Token baru; token lama di-revoke. Token plain hanya dikembalikan di
     * respons ini (rotate-token, API_DESIGN §2).
     */
    public function rotateToken(Device $device): array
    {
        return DB::transaction(function () use ($device) {
            $device->tokens()->whereNull('revoked_at')->update(['revoked_at' => now()]);

            $plain = $this->generateToken();
            $expiresAt = now()->addDays(30);

            DeviceToken::create([
                'device_id' => $device->id,
                'token_hash' => hash('sha256', $plain),
                'issued_at' => now(),
                'expires_at' => $expiresAt,
            ]);

            return [
                'token' => $plain,
                'expires_at' => $expiresAt->toIso8601String(),
            ];
        });
    }

    public function revokeDevice(Device $device): void
    {
        DB::transaction(function () use ($device) {
            $device->tokens()->whereNull('revoked_at')->update(['revoked_at' => now()]);
            $device->update(['revoked_at' => now()]);
        });
    }

    private function generateCode(): string
    {
        // Hindari karakter ambigus (0/O, 1/I) untuk code yang diketik manual.
        $alphabet = 'ABCDEFGHJKLMNPQRSTUVWXYZ23456789';

        return collect(range(1, self::CODE_LENGTH))
            ->map(fn () => $alphabet[random_int(0, strlen($alphabet) - 1)])
            ->implode('');
    }

    private function generateToken(): string
    {
        return Str::random(self::TOKEN_LENGTH);
    }

    private function audit(PairingCode $pairing, string $action): void
    {
        AuditLog::create([
            'user_id' => $pairing->user_id,
            'device_id' => $pairing->device_id,
            'action' => $action,
            'context' => ['pairing_code_id' => $pairing->id],
        ]);
    }
}

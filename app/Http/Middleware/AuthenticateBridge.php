<?php

namespace App\Http\Middleware;

use App\Models\Device;
use App\Models\DeviceToken;
use Closure;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Cache;
use Symfony\Component\HttpFoundation\Response;

/**
 * Autentikasi bridge via HMAC (openapi.yaml securityScheme bridgeHmac).
 *
 * Canonical request yang ditandatangani (newline-separated):
 *     METHOD \n PATH \n TIMESTAMP \n NONCE \n BODY_SHA256_HEX
 *
 * Kunci HMAC = sha256(token plain) - sama dengan yang disimpan server di
 * kolom device_tokens.token_hash. Bridge menghitung kunci dari token plain
 * yang hanya dilihat sekali saat pairing/rotate (ADR-010 redaksi kredensial).
 *
 * Anti-replay: timestamp harus dalam window +-300 detik (clock skew, §16
 * Fase 2) dan nonce unik per device selama window (disimpan di Redis).
 *
 * ponytail: bila nonce cache melebihi kapasitas Redis, pertimbangkan
 * Bloom filter atau tabel dedicated; saat ini Cache Redis sudah cukup.
 */
class AuthenticateBridge
{
    private const HEADER_SIGNATURE = 'X-Bridge-Signature';

    private const HEADER_DEVICE = 'X-Device-Id';

    private const HEADER_TIMESTAMP = 'X-Bridge-Timestamp';

    private const HEADER_NONCE = 'X-Bridge-Nonce';

    private const CLOCK_SKEW_SECONDS = 300;

    private const NONCE_TTL_SECONDS = 600;

    public function handle(Request $request, Closure $next): Response
    {
        $deviceId = $request->header(self::HEADER_DEVICE);
        $timestamp = $request->header(self::HEADER_TIMESTAMP);
        $nonce = $request->header(self::HEADER_NONCE);
        $signature = $request->header(self::HEADER_SIGNATURE);

        if (! $deviceId || ! $timestamp || ! $nonce || ! $signature) {
            return $this->unauthorized($request, 'missing_credentials', 'Header HMAC bridge tidak lengkap.');
        }

        if (! preg_match('/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i', (string) $deviceId)) {
            return $this->unauthorized($request, 'invalid_device_id', 'Device ID tidak valid.');
        }

        // Clock skew check (±300 detik).
        $now = time();
        $ts = (int) $timestamp;
        if (abs($now - $ts) > self::CLOCK_SKEW_SECONDS) {
            return $this->unauthorized($request, 'stale_timestamp', 'Timestamp di luar window yang diizinkan.');
        }

        $device = Device::find($deviceId);
        if (! $device || $device->revoked_at !== null) {
            return $this->unauthorized($request, 'device_not_found', 'Device tidak terdaftar atau dicabut.');
        }

        $token = $this->activeToken($device);
        if (! $token) {
            return $this->unauthorized($request, 'token_revoked', 'Token bridge tidak aktif.');
        }

        $expected = hash_hmac(
            'sha256',
            $this->canonicalRequest($request, $ts, $nonce),
            $token->token_hash
        );

        if (! hash_equals($expected, (string) $signature)) {
            return $this->unauthorized($request, 'invalid_signature', 'Tanda tangan HMAC tidak valid.');
        }

        // Anti-replay: nonce harus unik per device.
        $nonceKey = "bridge:nonce:{$deviceId}:{$nonce}";
        if (Cache::has($nonceKey)) {
            return $this->unauthorized($request, 'replay_detected', 'Nonce sudah dipakai.');
        }
        Cache::put($nonceKey, 1, self::NONCE_TTL_SECONDS);

        $request->attributes->set('bridge_device', $device);

        /** @var Response $response */
        $response = $next($request);

        return $response;
    }

    private function activeToken(Device $device): ?DeviceToken
    {
        return $device->tokens()
            ->whereNull('revoked_at')
            ->where(function ($query): void {
                $query->whereNull('expires_at')->orWhere('expires_at', '>', now());
            })
            ->first();
    }

    private function canonicalRequest(Request $request, int $timestamp, string $nonce): string
    {
        return implode("\n", [
            strtoupper($request->getMethod()),
            $request->getPathInfo(),
            (string) $timestamp,
            $nonce,
            hash('sha256', $request->getContent() ?: ''),
        ]);
    }

    private function unauthorized(Request $request, string $code, string $message): JsonResponse
    {
        return response()->json([
            'error' => [
                'code' => $code,
                'message' => $message,
                'details' => null,
                'request_id' => $request->attributes->get('request_id'),
            ],
        ], 401);
    }
}

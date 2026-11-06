<?php

namespace App\Http\Middleware;

use App\Models\IdempotencyKey;
use Closure;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Idempotency-Key (API_DESIGN §10, openapi.yaml IdempotencyKey parameter).
 *
 * Untuk operasi tulis (POST/PUT/DELETE/PATCH) yang membawa header Idempotency-Key:
 * 1. Hash key disimpan; jika ditemukan scope+key yang sama dan belum expired,
 *    respons asli di-replay.
 * 2. Jika key dipakai ulang untuk request berbeda (payload hash beda) -> 409.
 *
 * Implementasi minimal (ponytail: respons disimpan sebagai JSON di kolom
 * idempotency_keys.response_payload). Pindah ke Redis saat rate tinggi.
 */
class EnforceIdempotency
{
    public function handle(Request $request, Closure $next): Response
    {
        $key = $request->header('Idempotency-Key');

        if (! $key || ! $request->isMethod('POST|PUT|DELETE|PATCH')) {
            return $next($request);
        }

        $hash = hash('sha256', $key);
        $scope = $request->method().' '.$request->path();
        $payloadHash = hash('sha256', $request->getContent() ?: '');

        $existing = IdempotencyKey::query()
            ->where('key_hash', $hash)
            ->where('scope', $scope)
            ->where('expires_at', '>', now())
            ->first();

        if ($existing) {
            // Key dipakai ulang dengan payload berbeda -> konflik (DRY: 409).
            if ($existing->resource_id && $existing->resource_id !== $payloadHash) {
                return $this->conflict($request);
            }

            // Replay respons pertama (status + payload disimpan saat first-run).
            if ($existing->response_payload) {
                return response()->json(
                    $existing->response_payload['body'] ?? null,
                    $existing->response_payload['status'] ?? 200
                );
            }
        }

        $response = $next($request);

        if ($response instanceof JsonResponse && in_array($response->getStatusCode(), [200, 201, 202], true)) {
            IdempotencyKey::create([
                'key_hash' => $hash,
                'scope' => $scope,
                'resource_id' => $payloadHash,
                'response_payload' => [
                    'status' => $response->getStatusCode(),
                    'body' => json_decode($response->getContent() ?: 'null', true),
                ],
                'expires_at' => now()->addHours(24),
            ]);
        }

        return $response;
    }

    protected function conflict(Request $request): JsonResponse
    {
        return response()->json([
            'error' => [
                'code' => 'idempotency_conflict',
                'message' => 'Idempotency-Key sudah dipakai untuk permintaan berbeda.',
                'details' => null,
                'request_id' => $request->attributes->get('request_id'),
            ],
        ], 409);
    }
}

<?php

namespace App\Http\Controllers\Api\V1;

use App\Http\Controllers\Controller;
use Illuminate\Http\JsonResponse;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Redis;

/**
 * Health endpoints (API_DESIGN §9 / openapi.yaml /health, /health/ready).
 *
 * - GET /health: liveness probe, murah, tanpa dependensi.
 * - GET /health/ready: readiness probe - cek DB + Redis + Reverb.
 *   200 jika semua siap, 503 jika salah satu tidak siap.
 */
class HealthController extends Controller
{
    public function liveness(): JsonResponse
    {
        return response()->json([
            'status' => 'ok',
            'service' => 'agent-monitor-api',
            'time' => now()->toIso8601String(),
        ]);
    }

    public function readiness(): JsonResponse
    {
        $checks = [
            'database' => $this->checkDatabase(),
            'redis' => $this->checkRedis(),
            'reverb' => $this->checkReverb(),
        ];

        $ready = $checks['database'] && $checks['redis'] && $checks['reverb'];

        return response()->json([
            'status' => $ready ? 'ready' : 'not_ready',
            'checks' => $checks,
            'time' => now()->toIso8601String(),
        ], $ready ? 200 : 503);
    }

    private function checkDatabase(): bool
    {
        try {
            DB::connection()->getPdo();

            return true;
        } catch (\Throwable) {
            return false;
        }
    }

    private function checkRedis(): bool
    {
        try {
            $pong = Redis::connection()->ping();

            return $pong === true || $pong === '+P0';
        } catch (\Throwable) {
            return false;
        }
    }

    private function checkReverb(): bool
    {
        try {
            // Reverb server dijalankan via docker compose (SETUP.md).
            // Readiness = port menerima koneksi TCP.
            $host = (string) config('reverb.servers.reverb.hostname', '127.0.0.1');
            $port = (int) config('reverb.servers.reverb.port', 8080);
            $fp = @fsockopen($host, $port, $errno, $errstr, 2.0);

            if ($fp === false) {
                return false;
            }

            fclose($fp);

            return true;
        } catch (\Throwable) {
            return false;
        }
    }
}

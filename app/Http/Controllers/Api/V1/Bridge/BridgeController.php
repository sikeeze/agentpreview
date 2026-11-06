<?php

namespace App\Http\Controllers\Api\V1\Bridge;

use App\Http\Controllers\Controller;
use App\Models\Device;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;

/**
 * Endpoint bridge (API_DESIGN §7, openapi.yaml /bridge/*).
 *
 * Semua endpoint di sini diautentikasi via HMAC (middleware
 * AuthenticateBridge); device terlampir di request attribute
 * 'bridge_device'.
 */
class BridgeController extends Controller
{
    /**
     * POST /bridge/heartbeat - device melapor online + stats.
     *
     * ADR-006: is_online adalah turunan heartbeat, bukan status session.
     */
    public function heartbeat(Request $request): JsonResponse
    {
        $data = $request->validate([
            'device_id' => ['required', 'uuid'],
            'bridge_version' => ['required', 'string', 'max:32'],
            'os' => ['required', 'string', 'max:64'],
            'stats' => ['nullable', 'array'],
            'stats.cpu_percent' => ['nullable', 'numeric', 'min:0', 'max:100'],
            'stats.memory_mb' => ['nullable', 'numeric', 'min:0'],
            'stats.local_queue_size' => ['nullable', 'integer', 'min:0'],
        ]);

        $device = $this->bridgeDevice($request);

        // Device_id body harus cocok dengan device terautentikasi HMAC.
        if ($data['device_id'] !== $device->id) {
            return response()->json([
                'error' => [
                    'code' => 'invalid_device_id',
                    'message' => 'device_id body tidak cocok dengan device terautentikasi.',
                    'details' => null,
                    'request_id' => $request->attributes->get('request_id'),
                ],
            ], 403);
        }

        $device->update([
            'is_online' => true,
            'last_heartbeat_at' => now(),
            'bridge_version' => $data['bridge_version'],
        ]);

        return response()->json(null, 204);
    }

    private function bridgeDevice(Request $request): Device
    {
        $device = $request->attributes->get('bridge_device');
        \assert($device instanceof Device);

        return $device;
    }
}

<?php

namespace App\Http\Controllers\Api\V1\Device;

use App\Http\Controllers\Controller;
use App\Http\Resources\Api\V1\DeviceResource;
use App\Models\AuditLog;
use App\Models\Device;
use App\Services\PairingService;
use App\Support\Traits\CursorPaginates;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Http\Resources\Json\AnonymousResourceCollection;

class DeviceController extends Controller
{
    use CursorPaginates;

    public function __construct(private readonly PairingService $pairingService) {}

    public function index(Request $request): AnonymousResourceCollection
    {
        $devices = $request->user()
            ->devices()
            ->orderBy('created_at', 'desc')
            ->cursorPaginate($this->resolvePerPage());

        return DeviceResource::collection($devices);
    }

    public function show(Request $request, string $device): DeviceResource
    {
        $model = $request->user()
            ->devices()
            ->where('id', $device)
            ->firstOrFail();

        return new DeviceResource($model);
    }

    public function revoke(Request $request, string $device): JsonResponse
    {
        $model = $request->user()
            ->devices()
            ->where('id', $device)
            ->firstOrFail();

        $this->pairingService->revokeDevice($model);

        AuditLog::create([
            'user_id' => $request->user()->id,
            'device_id' => $model->id,
            'action' => 'device.revoke',
            'context' => ['name' => $model->name],
            'request_id' => $request->attributes->get('request_id'),
        ]);

        return response()->json(null, 204);
    }

    /**
     * DELETE /devices/{device} - revoke + hapus token (API_DESIGN §2).
     * Resource tidak dihapus fisik agar historis event tetap utuh.
     */
    public function destroy(Request $request, string $device): JsonResponse
    {
        $model = $request->user()
            ->devices()
            ->where('id', $device)
            ->firstOrFail();

        $this->pairingService->revokeDevice($model);

        AuditLog::create([
            'user_id' => $request->user()->id,
            'device_id' => $model->id,
            'action' => 'device.delete',
            'context' => ['name' => $model->name],
            'request_id' => $request->attributes->get('request_id'),
        ]);

        return response()->json(null, 204);
    }

    public function rotateToken(Request $request, string $device): JsonResponse
    {
        $model = $request->user()
            ->devices()
            ->where('id', $device)
            ->firstOrFail();

        $token = $this->pairingService->rotateToken($model);

        AuditLog::create([
            'user_id' => $request->user()->id,
            'device_id' => $model->id,
            'action' => 'device.rotate_token',
            'context' => [],
            'request_id' => $request->attributes->get('request_id'),
        ]);

        return response()->json([
            'data' => [
                'device_id' => $model->id,
                'token' => $token['token'],
                'token_expires_at' => $token['expires_at'],
            ],
        ], 200);
    }
}

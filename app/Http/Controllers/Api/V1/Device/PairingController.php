<?php

namespace App\Http\Controllers\Api\V1\Device;

use App\Http\Controllers\Controller;
use App\Models\AuditLog;
use App\Services\PairingException;
use App\Services\PairingService;
use Illuminate\Database\Eloquent\ModelNotFoundException;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;

class PairingController extends Controller
{
    public function __construct(private readonly PairingService $pairingService) {}

    /**
     * Buat kode pairing; code plain ditampilkan sekali (API_DESIGN §2).
     */
    public function createCode(Request $request): JsonResponse
    {
        $data = $request->validate([
            'device_name' => ['required', 'string', 'max:100'],
        ]);

        $code = $this->pairingService->createCode($request->user()->id);

        AuditLog::create([
            'user_id' => $request->user()->id,
            'device_id' => null,
            'action' => 'pairing_code.create',
            'context' => ['device_name' => $data['device_name']],
            'request_id' => $request->attributes->get('request_id'),
        ]);

        return response()->json(['data' => $code], 201);
    }

    /**
     * Pertukarkan kode pairing menjadi device + bridge token.
     */
    public function pair(Request $request): JsonResponse
    {
        $data = $request->validate([
            'pairing_code' => ['required', 'string', 'max:8'],
            'device_name' => ['required', 'string', 'max:100'],
            'os' => ['required', 'string', 'max:50'],
            'bridge_version' => ['nullable', 'string', 'max:20'],
        ]);

        try {
            $result = $this->pairingService->pair(
                $data['pairing_code'],
                $data['device_name'],
                $data['os'],
                $data['bridge_version'] ?? null
            );

            return response()->json([
                'data' => [
                    'device_id' => $result['device']->id,
                    'token' => $result['token'],
                    'token_expires_at' => $result['expires_at'],
                ],
            ], 200);
        } catch (PairingException $e) {
            throw ValidationException::withMessages([
                'pairing_code' => $e->getMessage(),
            ]);
        } catch (ModelNotFoundException $e) {
            throw ValidationException::withMessages([
                'pairing_code' => 'Kode pairing tidak ditemukan.',
            ]);
        }
    }
}

<?php

use App\Http\Controllers\Api\V1\Auth\LoginController;
use App\Http\Controllers\Api\V1\Bridge\BridgeController;
use App\Http\Controllers\Api\V1\Device\DeviceController;
use App\Http\Controllers\Api\V1\Device\PairingController;
use App\Http\Controllers\Api\V1\HealthController;
use App\Http\Middleware\AssignRequestId;
use App\Http\Middleware\AuthenticateBridge;
use App\Http\Middleware\EnsureJsonResponse;
use App\Http\Middleware\SetETag;
use Illuminate\Session\Middleware\StartSession;
use Illuminate\Support\Facades\Route;

Route::prefix('v1')
    ->middleware([EnsureJsonResponse::class, AssignRequestId::class])
    ->group(function (): void {

        // Auth (API_DESIGN §1) - cookie-based session (Sanctum stateful)
        Route::middleware(StartSession::class)->group(function (): void {
            Route::post('auth/login', [LoginController::class, 'login'])
                ->middleware('throttle:api-login');
            Route::post('auth/logout', [LoginController::class, 'logout'])
                ->middleware('auth:sanctum');
            Route::get('auth/me', [LoginController::class, 'me'])
                ->middleware('auth:sanctum');

            // Devices & pairing (API_DESIGN §2)
            Route::middleware('auth:sanctum')->group(function (): void {
                Route::post('devices/pairing-codes', [PairingController::class, 'createCode']);
                Route::post('devices/pair', [PairingController::class, 'pair'])
                    ->middleware('throttle:5,1');
                Route::get('devices', [DeviceController::class, 'index'])
                    ->middleware(SetETag::class);
                Route::get('devices/{device}', [DeviceController::class, 'show'])
                    ->middleware(SetETag::class);
                Route::post('devices/{device}/revoke', [DeviceController::class, 'revoke']);
                Route::delete('devices/{device}', [DeviceController::class, 'destroy']);
                Route::post('devices/{device}/rotate-token', [DeviceController::class, 'rotateToken']);
            });
        });

        // Operational (API_DESIGN §9) - stateless + ETag
        Route::get('health', [HealthController::class, 'liveness'])->middleware(SetETag::class);
        Route::get('health/ready', [HealthController::class, 'readiness'])->middleware(SetETag::class);

        // Bridge (API_DESIGN §7) - HMAC auth, stateless, prefix /bridge
        Route::prefix('bridge')
            ->middleware([AuthenticateBridge::class, 'throttle:bridge'])
            ->group(function (): void {
                Route::post('heartbeat', [BridgeController::class, 'heartbeat'])
                    ->middleware('throttle:30,1');
            });
    });

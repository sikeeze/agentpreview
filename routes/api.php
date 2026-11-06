<?php

use App\Http\Controllers\Api\V1\Auth\LoginController;
use App\Http\Controllers\Api\V1\HealthController;
use App\Http\Middleware\AssignRequestId;
use App\Http\Middleware\EnsureJsonResponse;
use App\Http\Middleware\SetETag;
use Illuminate\Session\Middleware\StartSession;
use Illuminate\Support\Facades\Route;

/*
|--------------------------------------------------------------------------
| API Routes - AI Agent Monitor (API_DESIGN.md, docs/openapi.yaml)
|--------------------------------------------------------------------------
| Prefix /api/v1 (lihat bootstrap/app.php -> withRouting api).
| Semua respons JSON (EnsureJsonResponse) + X-Request-Id (AssignRequestId).
|
| Catatan: endpoint auth memakai cookie-based session (Sanctum stateful),
| sehingga middleware StartSession disisipkan secara eksplisit. Endpoint
| operational (health) tidak butuh session - tetap stateless.
*/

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
        });

        // Operational (API_DESIGN §9) - stateless + ETag
        Route::get('health', [HealthController::class, 'liveness'])->middleware(SetETag::class);
        Route::get('health/ready', [HealthController::class, 'readiness'])->middleware(SetETag::class);
    });

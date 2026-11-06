<?php

namespace App\Support\Exceptions;

use Illuminate\Auth\AuthenticationException;
use Illuminate\Database\Eloquent\ModelNotFoundException;
use Illuminate\Foundation\Exceptions\Handler as ExceptionHandler;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Illuminate\Validation\ValidationException;
use Symfony\Component\HttpKernel\Exception\HttpException;
use Symfony\Component\HttpKernel\Exception\NotFoundHttpException;
use Symfony\Component\Routing\Exceptions\MethodNotAllowedHttpException;
use Throwable;

/**
 * Format error baku untuk semua permintaaan /api/* (API_DESIGN §10).
 *
 * { "error": { "code", "message", "details", "request_id" } }
 *
 * code memakai snake_case identifier stabil untuk konsumsi programatik
 * (mis. invalid_credentials, not_found, validation_failed), bukan teks bebas.
 *
 * DaftarException handler ini didaftarkan di bootstrap/app.php via
 * $exceptions->renderable(). Implementasi render() selalu mengembalikan
 * respons untuk /api/*, dan null untuk lainnya (parent yang mengambil alih).
 */
class ApiExceptionHandler extends ExceptionHandler
{
    public function render($request, Throwable $e)
    {
        if (! $request->is('api/*')) {
            return parent::render($request, $e);
        }

        return $this->renderApi($request, $e);
    }

    protected function renderApi(Request $request, Throwable $e): JsonResponse
    {
        $requestId = $request->attributes->get('request_id');

        if ($e instanceof ValidationException) {
            return $this->json($requestId, 'validation_failed', 'Data tidak valid.', 422, $e->errors());
        }

        if ($e instanceof AuthenticationException) {
            return $this->json($requestId, 'unauthenticated', 'Autentikasi diperlukan.', 401);
        }

        if ($e instanceof ModelNotFoundException) {
            return $this->json($requestId, 'not_found', 'Sumber daya tidak ditemukan.', 404);
        }

        if ($e instanceof MethodNotAllowedHttpException) {
            return $this->json($requestId, 'method_not_allowed', 'Metode HTTP tidak diizinkan.', 405);
        }

        if ($e instanceof NotFoundHttpException) {
            return $this->json($requestId, 'not_found', 'Endpoint tidak ditemukan.', 404);
        }

        if ($e instanceof HttpException) {
            $code = $e->getStatusCode() === 429
                ? 'rate_limited'
                : 'http_error';

            return $this->json($requestId, $code, $e->getMessage() ?: 'Kesalahan HTTP.', $e->getStatusCode());
        }

        return $this->json($requestId, 'server_error', 'Kesalahan server internal.', 500);
    }

    protected function json(?string $requestId, string $code, string $message, int $status, mixed $details = null): JsonResponse
    {
        return response()->json([
            'error' => [
                'code' => $code,
                'message' => $message,
                'details' => $details,
                'request_id' => $requestId,
            ],
        ], $status);
    }
}

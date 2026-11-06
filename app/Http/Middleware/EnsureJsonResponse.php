<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Memaksa semua respons /api/* berupa JSON dan menyetel header umum.
 *
 * API_DESIGN §10: format error baku { error: { code, message, details, request_id } };
 * middleware ini hanya memastikan content-type & accept, bukan membungkus body.
 * Setiap permintaan non-JSON (mis. HTML dari browser) dikembalikan 406.
 */
class EnsureJsonResponse
{
    public function handle(Request $request, Closure $next): Response
    {
        if (! $request->expectsJson()) {
            return response()->json([
                'error' => [
                    'code' => 'not_acceptable',
                    'message' => 'API hanya menerima permintaan JSON (Accept: application/json).',
                    'details' => null,
                    'request_id' => $request->attributes->get('request_id'),
                ],
            ], 406);
        }

        return $next($request);
    }
}

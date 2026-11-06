<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\Context;
use Illuminate\Support\Str;
use Symfony\Component\HttpFoundation\Response;

/**
 * Menyetel X-Request-Id pada setiap permintaan API.
 *
 * API_DESIGN §10: header X-Request-Id untuk pelacakan end-to-end.
 * - Jika klien mengirim header X-Request-Id, gunakan kembali (trace lanjutan).
 * - Jika tidak, buat UUID baru.
 * - Disimpan di Context (logFriendly) + request attributes + response header.
 */
class AssignRequestId
{
    public function handle(Request $request, Closure $next): Response
    {
        $requestId = $request->header('X-Request-Id');

        if (! $requestId || ! Str::isUuid($requestId)) {
            $requestId = (string) Str::uuid();
        }

        $request->attributes->set('request_id', $requestId);
        Context::add('request_id', $requestId);

        $response = $next($request);
        $response->headers->set('X-Request-Id', $requestId);

        return $response;
    }
}

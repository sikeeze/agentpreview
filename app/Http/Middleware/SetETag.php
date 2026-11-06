<?php

namespace App\Http\Middleware;

use Closure;
use Illuminate\Http\JsonResponse;
use Illuminate\Http\Request;
use Symfony\Component\HttpFoundation\Response;

/**
 * Menyetel ETag pada respons JSON (API_DESIGN §10).
 *
 * ETag dihitung dari konten respons (weak ETag), sehingga klien dapat
 * mengirim If-None-Match dan menerima 304 ketika resource tidak berubah.
 * Dipasang pada endpoint resource jarang berubah (GET device, agent types).
 */
class SetETag
{
    public function handle(Request $request, Closure $next): Response
    {
        $response = $next($request);

        if ($response instanceof JsonResponse && $response->getStatusCode() === 200) {
            $etag = 'W/"'.hash('xxh64', $response->getContent() ?: '').'"';

            if ($request->header('If-None-Match') === $etag) {
                $response->setStatusCode(304);
                $response->setContent(null);

                return $response;
            }

            $response->headers->set('ETag', $etag);
        }

        return $response;
    }
}

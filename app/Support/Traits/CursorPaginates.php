<?php

namespace App\Support\Traits;

use Illuminate\Contracts\Pagination\CursorPaginator;
use Illuminate\Database\Eloquent\Builder;
use Illuminate\Support\Facades\Request;

/**
 * Cursor pagination seragam untuk endpoint daftar (API_DESIGN §10).
 *
 * Mengikuti standar: parameter `cursor`, `per_page` default 20, maksimal 100.
 * Mendelegasikan Paginator Laravel (cursorPaginate) lalu memastikan orderBy
 * sudah diatur (syarat cursor pagination) dan membatasi per_page.
 *
 * ponytail: bila nanti perlu metadata next_cursor berbeda per resource,
 * timpa cursorMeta() di pemakaian langsung, jangan tambahkan subclass.
 */
trait CursorPaginates
{
    /**
     * Batas atas per_page agar payload respons tetap kecil (mobile-friendly).
     */
    protected int $perPageMax = 100;

    protected int $perPageDefault = 20;

    /**
     * @param  Builder<self>  $query
     */
    protected function applyCursorPagination(Builder $query): CursorPaginator
    {
        return $query->cursorPaginate(
            perPage: $this->resolvePerPage(),
            cursorName: 'cursor',
        );
    }

    protected function resolvePerPage(): int
    {
        $requested = Request::integer('per_page', $this->perPageDefault);

        return max(1, min($requested, $this->perPageMax));
    }
}

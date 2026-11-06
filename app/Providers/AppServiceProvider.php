<?php

namespace App\Providers;

use Illuminate\Cache\RateLimiting\Limit;
use Illuminate\Http\Request;
use Illuminate\Support\Facades\RateLimiter;
use Illuminate\Support\ServiceProvider;

class AppServiceProvider extends ServiceProvider
{
    /**
     * Register any application services.
     */
    public function register(): void
    {
        //
    }

    /**
     * Bootstrap any application services.
     */
    public function boot(): void
    {
        // API_DESIGN §1: 5 permintaan/menit per IP + 10/menit per akun (email).
        RateLimiter::for('api-login', function (Request $request) {
            return [
                Limit::perMinute(5)->by($request->ip()),
                Limit::perMinute(10)->by($request->input('email') ?? $request->ip()),
            ];
        });

        // API_DESIGN §7: bridge 60 request/menit per device. Heartbeat
        // sendiri dibatasi lebih ketat (30/menit) di route.
        RateLimiter::for('bridge', function (Request $request) {
            return Limit::perMinute(60)->by($request->header('X-Device-Id') ?? $request->ip());
        });
    }
}

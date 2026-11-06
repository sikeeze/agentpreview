<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::table('idempotency_keys', function (Blueprint $table) {
            // Respons pertama disimpan untuk replay (EnforceIdempotency middleware).
            // null = request ditolak (non-2xx), tidak di-replay.
            $table->json('response_payload')->nullable()->after('resource_id');
        });
    }

    public function down(): void
    {
        Schema::table('idempotency_keys', function (Blueprint $table) {
            $table->dropColumn('response_payload');
        });
    }
};

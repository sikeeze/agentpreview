<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('device_tokens', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('device_id')->constrained('devices')->cascadeOnDelete();
            // Hash, bukan plain token: STORAGE.md SECURITY.md §token-storage.
            $table->string('token_hash', 96)->unique();
            $table->timestamp('issued_at');
            $table->timestamp('expires_at')->nullable();
            $table->timestamp('revoked_at')->nullable();

            // DATABASE_DESIGN §3: revoke/rotation berdasarkan status & expiry.
            $table->index(['revoked_at', 'expires_at'], 'device_tokens_status_expires_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('device_tokens');
    }
};

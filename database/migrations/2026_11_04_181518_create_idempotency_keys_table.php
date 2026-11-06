<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('idempotency_keys', function (Blueprint $table) {
            $table->uuid('id')->primary();
            // Hash dari Idempotency-Key header: plain key tidak disimpan (SECURITY.md).
            $table->string('key_hash', 96)->unique();
            // scope: command.create, bridge.events.post, dll.
            $table->string('scope', 64);
            // resource_id: id command/event yang dihasilkan (untuk replay response).
            $table->uuid('resource_id')->nullable();
            $table->timestamp('expires_at');
            $table->timestamps();

            $table->index(['scope', 'expires_at'], 'idempotency_scope_expires_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('idempotency_keys');
    }
};

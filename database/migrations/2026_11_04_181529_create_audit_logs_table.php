<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('audit_logs', function (Blueprint $table) {
            $table->uuid('id')->primary();
            // user_id nullable: audit bisa dicatat untuk event sistem/bridge.
            $table->foreignUuid('user_id')->nullable()->constrained('users')->nullOnDelete();
            $table->foreignUuid('device_id')->nullable()->constrained('devices')->nullOnDelete();
            // action: device.pair, device.revoke, command.send, approval.decide, dll.
            $table->string('action', 96);
            // context: detail aksi (ip, user agent, nilai lama/baru) - ADR-010 redaksi.
            $table->json('context');
            // X-Request-Id untuk melacak request end-to-end.
            $table->string('request_id', 64)->nullable();
            $table->timestamp('created_at');

            // DATABASE_DESIGN §3: audit trail per pengguna.
            $table->index(['user_id', 'created_at'], 'audit_logs_user_created_index');
            $table->index('request_id', 'audit_logs_request_id_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('audit_logs');
    }
};

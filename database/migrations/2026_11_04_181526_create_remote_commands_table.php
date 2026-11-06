<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('remote_commands', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('session_id')->constrained('agent_sessions')->cascadeOnDelete();
            // type: send_instruction, interrupt, stop_session (ADR-008).
            $table->string('type', 32);
            // STATE_MACHINES §2: pending, dispatched, executing, succeeded,
            // failed, expired, cancelled, interrupted.
            $table->string('status', 32)->default('pending');
            // ADR-012: payload maksimal 32 KiB.
            $table->json('payload');
            // Idempotency: foreign key ke idempotency_keys, unique di sisi result.
            $table->foreignUuid('idempotency_key_id')
                ->nullable()
                ->constrained('idempotency_keys')
                ->nullOnDelete();
            // API_DESIGN §6: TTL default 60 detik (ADR-011 long-poll 30/60 detik).
            $table->unsignedInteger('ttl_seconds')->default(60);
            $table->timestamps();
            $table->timestamp('dispatched_at')->nullable();
            $table->timestamp('executing_at')->nullable();
            $table->timestamp('completed_at')->nullable();

            // DATABASE_DESIGN §3: ambil antrian FIFO per session.
            $table->index(['session_id', 'status'], 'commands_session_status_index');
            // DATABASE_DESIGN §3: job expiry command.
            $table->index(['status', 'completed_at'], 'commands_status_completed_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('remote_commands');
    }
};

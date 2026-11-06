<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('agent_events', function (Blueprint $table) {
            $table->uuid('event_id')->primary();
            // DATABASE_DESIGN §5: cascade delete saat session dihapus (data operasional).
            $table->foreignUuid('session_id')->constrained('agent_sessions')->cascadeOnDelete();
            $table->foreignUuid('device_id')->constrained('devices')->cascadeOnDelete();
            // Sequence per session: deteksi celah & duplikasi (DATABASE_DESIGN §3).
            $table->unsignedBigInteger('sequence');
            // Tipe event: session.status_changed, command.status_changed, token_usage, dll.
            $table->string('type', 96);
            $table->timestamp('occurred_at');
            // ADR-012: payload command maksimal 32 KiB.
            $table->json('payload');

            $table->unique(['session_id', 'sequence'], 'agent_events_session_sequence_unique');
            // DATABASE_DESIGN §3: query aktivitas device di dashboard.
            $table->index(['device_id', 'occurred_at'], 'agent_events_device_occurred_index');
            // DATABASE_DESIGN §3: cursor pagination event per session.
            $table->index(['session_id', 'occurred_at'], 'agent_events_session_occurred_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('agent_events');
    }
};

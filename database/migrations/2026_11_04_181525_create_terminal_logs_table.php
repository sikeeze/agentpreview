<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('terminal_logs', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('session_id')->constrained('agent_sessions')->cascadeOnDelete();
            // Sequence per session: cursor pagination output terminal.
            $table->unsignedBigInteger('sequence');
            // stream: stdout | stderr | system (STATE_MACHINES §3 dashboard flow).
            $table->string('stream', 16);
            // ADR-009: output ANSI dipertahankan apa adanya.
            $table->text('payload');
            $table->timestamp('occurred_at');

            // DATABASE_DESIGN §3: cursor pagination output terminal.
            $table->index(['session_id', 'sequence'], 'terminal_logs_session_sequence_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('terminal_logs');
    }
};

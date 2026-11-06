<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('command_results', function (Blueprint $table) {
            $table->uuid('id')->primary();
            // DATABASE_DESIGN §5: cascade delete mengikuti command.
            $table->foreignUuid('command_id')->constrained('remote_commands')->cascadeOnDelete();
            $table->boolean('success');
            // ADR-009: output ANSI dipertahankan apa adanya.
            $table->text('output')->nullable();
            $table->smallInteger('exit_code')->nullable();
            $table->timestamp('completed_at');

            // Idempotency: satu result per command + lookup by key.
            $table->foreignUuid('idempotency_key_id')
                ->nullable()
                ->constrained('idempotency_keys')
                ->nullOnDelete();
            $table->unique('idempotency_key_id', 'command_results_idempotency_unique');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('command_results');
    }
};

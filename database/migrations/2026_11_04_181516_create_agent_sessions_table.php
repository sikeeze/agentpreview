<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('agent_sessions', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('user_id')->constrained('users')->cascadeOnDelete();
            // DATABASE_DESIGN §5: restrict delete device & project; session data historis.
            $table->foreignUuid('device_id')->constrained('devices')->restrictOnDelete();
            $table->foreignUuid('project_id')->constrained('projects')->restrictOnDelete();
            $table->foreignUuid('agent_type_id')->constrained('agent_types')->restrictOnDelete();
            // PID proses CLI di komputer user (dilaporkan bridge).
            $table->unsignedInteger('pid')->nullable();
            // STATE_MACHINES §1: idle, starting, running, waiting_input,
            // waiting_approval, completed, failed, stopped, unknown.
            $table->string('status', 32)->default('idle');
            $table->timestamp('started_at')->nullable();
            $table->timestamp('ended_at')->nullable();
            $table->smallInteger('exit_code')->nullable();
            $table->timestamp('last_activity_at')->nullable();
            $table->text('error')->nullable();
            $table->timestamps();

            // DATABASE_DESIGN §3: dashboard session aktif & ambil session per device.
            $table->index(['user_id', 'status'], 'sessions_user_status_index');
            $table->index(['device_id', 'status'], 'sessions_device_status_index');
            $table->index('last_activity_at', 'agent_sessions_last_activity_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('agent_sessions');
    }
};

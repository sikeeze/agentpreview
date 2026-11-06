<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('devices', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('user_id')->constrained('users')->cascadeOnDelete();
            $table->string('name');
            $table->string('os', 64);
            $table->string('bridge_version', 32)->nullable();
            // ADR-006: is_online turunan bridge heartbeat, bukan status session.
            $table->boolean('is_online')->default(false);
            $table->timestamp('last_heartbeat_at')->nullable();
            $table->timestamps();
            $table->timestamp('revoked_at')->nullable();

            // DATABASE_DESIGN §3: dashboard list device online status.
            $table->index(['user_id', 'is_online'], 'devices_user_online_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('devices');
    }
};

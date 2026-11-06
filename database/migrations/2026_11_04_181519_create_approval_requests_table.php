<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('approval_requests', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('session_id')->constrained('agent_sessions')->cascadeOnDelete();
            $table->string('description');
            // status: pending, approved, rejected, expired (SECURITY.md §approval).
            $table->string('status', 32)->default('pending');
            $table->timestamps();
            $table->timestamp('resolved_at')->nullable();

            $table->index(['session_id', 'status'], 'approvals_session_status_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('approval_requests');
    }
};

<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('projects', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('user_id')->constrained('users')->cascadeOnDelete();
            // DATABASE_DESIGN §5: restrict delete device; project menahan referensi.
            $table->foreignUuid('device_id')->constrained('devices')->restrictOnDelete();
            $table->string('name');
            // Path lokal di komputer user (device), disimpan apa adanya.
            $table->string('local_path');
            $table->string('language', 32)->nullable();
            $table->string('repo_url')->nullable();
            $table->timestamp('last_activity_at')->nullable();
            $table->timestamps();

            $table->index(['user_id', 'last_activity_at'], 'projects_user_activity_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('projects');
    }
};

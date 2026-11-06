<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('agent_types', function (Blueprint $table) {
            $table->uuid('id')->primary();
            // slug dipakai di endpoint & pairing (mis. "hermes", "opencode").
            $table->string('slug', 64)->unique();
            $table->string('name');
            // Adapter yang menangani CLI ini (App\Agents\...), di-resolve oleh Bridge.
            $table->string('adapter_class');
            $table->string('version_required', 64)->nullable();
            // capabilities: {oneshot: bool, resume: bool, interrupt: bool, ...}
            $table->json('capabilities');
            $table->timestamps();
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('agent_types');
    }
};

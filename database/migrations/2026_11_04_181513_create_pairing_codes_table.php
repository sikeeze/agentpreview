<?php

use Illuminate\Database\Migrations\Migration;
use Illuminate\Database\Schema\Blueprint;
use Illuminate\Support\Facades\Schema;

return new class extends Migration
{
    public function up(): void
    {
        Schema::create('pairing_codes', function (Blueprint $table) {
            $table->uuid('id')->primary();
            $table->foreignUuid('user_id')->constrained('users')->cascadeOnDelete();
            // device_id nullable: kode dibuat user sebelum device di-pair.
            $table->foreignUuid('device_id')->nullable()->constrained('devices')->nullOnDelete();
            // Hash: kode yang diketik user tidak disimpan plain (SECURITY.md).
            $table->string('code_hash', 96)->unique();
            // API_DESIGN §2: max 5 percobaan per kode.
            $table->unsignedSmallInteger('attempts')->default(0);
            // API_DESIGN §2: TTL 10 menit.
            $table->timestamp('expires_at');
            $table->timestamp('used_at')->nullable();
            $table->timestamps();

            $table->index('expires_at', 'pairing_codes_expires_index');
        });
    }

    public function down(): void
    {
        Schema::dropIfExists('pairing_codes');
    }
};

<?php

namespace Database\Factories;

use App\Models\PairingCode;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<PairingCode>
 */
class PairingCodeFactory extends Factory
{
    /**
     * Define the model's default state.
     *
     * @return array<string, mixed>
     */
    public function definition(): array
    {
        return [
            'id' => Str::uuid()->toString(),
            'user_id' => User::factory(),
            'device_id' => null,
            'code_hash' => Str::random(64),
            'attempts' => 0,
            'expires_at' => now()->addMinutes(10),
        ];
    }
}

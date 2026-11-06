<?php

namespace Database\Factories;

use App\Models\IdempotencyKey;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<IdempotencyKey>
 */
class IdempotencyKeyFactory extends Factory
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
            'key_hash' => Str::random(64),
            'scope' => fake()->randomElement(['command.create', 'bridge.events.post']),
            'resource_id' => null,
            'expires_at' => now()->addHours(24),
        ];
    }
}

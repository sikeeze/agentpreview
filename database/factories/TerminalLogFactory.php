<?php

namespace Database\Factories;

use App\Models\AgentSession;
use App\Models\TerminalLog;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<TerminalLog>
 */
class TerminalLogFactory extends Factory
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
            'session_id' => AgentSession::factory(),
            'sequence' => fake()->unique()->randomNumber(7),
            'stream' => fake()->randomElement(['stdout', 'stderr', 'system']),
            'payload' => fake()->sentence(),
            'occurred_at' => now(),
        ];
    }
}

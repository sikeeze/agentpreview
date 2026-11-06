<?php

namespace Database\Factories;

use App\Models\AgentSession;
use App\Models\RemoteCommand;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<RemoteCommand>
 */
class RemoteCommandFactory extends Factory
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
            'type' => fake()->randomElement(['send_instruction', 'interrupt', 'stop_session']),
            'status' => 'pending',
            'payload' => ['instruction' => fake()->sentence()],
            'idempotency_key_id' => null,
            'ttl_seconds' => 60,
        ];
    }
}

<?php

namespace Database\Factories;

use App\Models\AgentEvent;
use App\Models\AgentSession;
use App\Models\Device;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<AgentEvent>
 */
class AgentEventFactory extends Factory
{
    /**
     * Define the model's default state.
     *
     * @return array<string, mixed>
     */
    public function definition(): array
    {
        return [
            'event_id' => Str::uuid()->toString(),
            'session_id' => AgentSession::factory(),
            'device_id' => Device::factory(),
            'sequence' => fake()->unique()->randomNumber(7),
            'type' => fake()->randomElement(['session.status_changed', 'command.status_changed', 'token_usage', 'tool.call', 'tool.result']),
            'occurred_at' => now(),
            'payload' => ['text' => fake()->sentence()],
        ];
    }
}

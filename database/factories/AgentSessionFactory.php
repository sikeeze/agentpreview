<?php

namespace Database\Factories;

use App\Models\AgentSession;
use App\Models\AgentType;
use App\Models\Device;
use App\Models\Project;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<AgentSession>
 */
class AgentSessionFactory extends Factory
{
    /**
     * Define the model's default state.
     *
     * @return array<string, mixed>
     */
    public function definition(): array
    {
        $statuses = ['idle', 'starting', 'running', 'waiting_input', 'waiting_approval', 'completed', 'failed', 'stopped', 'unknown'];

        return [
            'id' => Str::uuid()->toString(),
            'user_id' => User::factory(),
            'device_id' => Device::factory(),
            'project_id' => Project::factory(),
            'agent_type_id' => AgentType::factory(),
            'pid' => fake()->optional(0.6)->randomNumber(5),
            'status' => fake()->randomElement($statuses),
            'started_at' => now(),
            'ended_at' => null,
            'exit_code' => null,
            'last_activity_at' => now(),
        ];
    }
}

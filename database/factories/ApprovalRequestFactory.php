<?php

namespace Database\Factories;

use App\Models\AgentSession;
use App\Models\ApprovalRequest;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<ApprovalRequest>
 */
class ApprovalRequestFactory extends Factory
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
            'description' => fake()->sentence(),
            'status' => 'pending',
        ];
    }
}

<?php

namespace Database\Factories;

use App\Models\AuditLog;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<AuditLog>
 */
class AuditLogFactory extends Factory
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
            'action' => fake()->randomElement(['device.pair', 'device.revoke', 'command.send', 'approval.decide', 'session.stop']),
            'context' => ['ip' => fake()->ipv4()],
            'request_id' => Str::uuid()->toString(),
        ];
    }
}

<?php

namespace Database\Factories;

use App\Models\Device;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<Device>
 */
class DeviceFactory extends Factory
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
            'name' => fake()->randomElement(['Laptop-Kantor', 'PC-Rumah', 'Notebook-Addonis']).'-'.fake()->randomNumber(2),
            'os' => fake()->randomElement(['windows', 'macos', 'linux']),
            'bridge_version' => '0.1.'.fake()->randomNumber(2),
            'is_online' => fake()->boolean(1),
            'last_heartbeat_at' => fake()->dateTimeThisMonth(),
        ];
    }
}

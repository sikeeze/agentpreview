<?php

namespace Database\Factories;

use App\Models\Device;
use App\Models\DeviceToken;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<DeviceToken>
 */
class DeviceTokenFactory extends Factory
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
            'device_id' => Device::factory(),
            // Hash bearer token yang diterbitkan ke bridge.
            'token_hash' => Str::random(64),
            'issued_at' => now(),
            'expires_at' => now()->addDays(30),
        ];
    }
}

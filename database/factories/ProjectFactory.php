<?php

namespace Database\Factories;

use App\Models\Device;
use App\Models\Project;
use App\Models\User;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<Project>
 */
class ProjectFactory extends Factory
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
            'device_id' => Device::factory(),
            'name' => fake()->randomElement(['api-gateway', 'web-dashboard', 'mobile-app', 'cli-tool']),
            'local_path' => 'C:\\Projects\\'.fake()->slug(),
            'language' => fake()->randomElement(['php', 'typescript', 'python', 'rust']),
            'repo_url' => fake()->optional(0.7)->url(),
            'last_activity_at' => fake()->dateTimeThisMonth(),
        ];
    }
}

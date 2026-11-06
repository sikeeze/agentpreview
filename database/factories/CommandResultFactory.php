<?php

namespace Database\Factories;

use App\Models\CommandResult;
use App\Models\RemoteCommand;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<CommandResult>
 */
class CommandResultFactory extends Factory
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
            'command_id' => RemoteCommand::factory(),
            'success' => fake()->boolean(70),
            'output' => fake()->paragraph(),
            'exit_code' => fake()->optional(0.7)->randomNumber(1),
            'completed_at' => now(),
            'idempotency_key_id' => null,
        ];
    }
}

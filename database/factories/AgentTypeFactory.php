<?php

namespace Database\Factories;

use App\Models\AgentType;
use Illuminate\Database\Eloquent\Factories\Factory;
use Illuminate\Support\Str;

/**
 * @extends Factory<AgentType>
 */
class AgentTypeFactory extends Factory
{
    /**
     * Define the model's default state.
     *
     * @return array<string, mixed>
     */
    public function definition(): array
    {
        $slugs = ['hermes', 'opencode', 'claude-code', 'codex'];
        $names = ['Hermes Agent', 'OpenCode', 'Claude Code', 'Codex CLI'];
        $adapters = [
            'hermes' => 'HermesAdapter',
            'opencode' => 'OpenCodeAdapter',
            'claude-code' => 'ClaudeCodeAdapter',
            'codex' => 'CodexAdapter',
        ];
        $idx = array_rand($slugs);

        return [
            'id' => Str::uuid()->toString(),
            'slug' => $slugs[$idx],
            'name' => $names[$idx],
            'adapter_class' => 'App\Agents\\'.$adapters[$slugs[$idx]],
            'version_required' => null,
            'capabilities' => [
                'oneshot' => true,
                'resume' => true,
                'interrupt' => false,
            ],
        ];
    }
}

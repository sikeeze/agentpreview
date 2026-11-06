<?php

namespace Database\Seeders;

use App\Models\AgentType;
use Illuminate\Database\Seeder;
use Illuminate\Support\Str;

/**
 * Seed agent_types dengan CLI yang terverifikasi di mesin ini
 * (docs/CLI_CAPABILITY_MATRIX.md, Fase 1).
 *
 * Hermes dan OpenCode: terverifikasi fungsional (adapter prioritas, ADR-001).
 * Claude Code: CLI terpasang tapi belum login -> permission/approval UNVERIFIED.
 * Codex CLI: tidak terpasang -> seluruhnya UNVERIFIED.
 */
class AgentTypeSeeder extends Seeder
{
    public function run(): void
    {
        $types = [
            [
                'slug' => 'hermes',
                'name' => 'Hermes Agent',
                'adapter_class' => 'App\\Agents\\HermesAdapter',
                'version_required' => '>=0.21.0',
                'capabilities' => [
                    'oneshot' => true,
                    'resume' => true,
                    'stream_json' => true,
                    'session_id' => true,
                    // UNVERIFIED (CLI_CAPABILITY_MATRIX.md): butuh pembuktian tool call berbahaya.
                    'approval_programmatic' => false,
                    'waiting_input_event' => false,
                    'interrupt' => false,
                ],
            ],
            [
                'slug' => 'opencode',
                'name' => 'OpenCode',
                'adapter_class' => 'App\\Agents\\OpenCodeAdapter',
                'version_required' => '>=1.19.0',
                'capabilities' => [
                    'oneshot' => true,
                    'resume' => true,
                    'stream_json' => true,
                    'session_id' => true,
                    'token_usage' => true,
                    // UNVERIFIED: tidak ada event approval di JSONL.
                    'approval_programmatic' => false,
                    'waiting_input_event' => false,
                    'interrupt' => false,
                ],
            ],
            [
                'slug' => 'claude-code',
                'name' => 'Claude Code',
                'adapter_class' => 'App\\Agents\\ClaudeCodeAdapter',
                'version_required' => '>=2.1.0',
                'capabilities' => [
                    'oneshot' => false,
                    'resume' => false,
                    'stream_json' => false,
                    'session_id' => false,
                    // CLI terpasang tapi Not logged in saat Fase 1 -> UNVERIFIED.
                    'approval_programmatic' => false,
                    'waiting_input_event' => false,
                    'interrupt' => false,
                ],
            ],
            [
                'slug' => 'codex',
                'name' => 'Codex CLI',
                'adapter_class' => 'App\\Agents\\CodexAdapter',
                'version_required' => null,
                'capabilities' => [
                    // CLI tidak terpasang di mesin ini -> seluruhnya UNVERIFIED.
                    'oneshot' => false,
                    'resume' => false,
                    'stream_json' => false,
                    'session_id' => false,
                    'approval_programmatic' => false,
                    'waiting_input_event' => false,
                    'interrupt' => false,
                ],
            ],
        ];

        foreach ($types as $type) {
            AgentType::updateOrCreate(
                ['slug' => $type['slug']],
                array_merge($type, [
                    // id diisi manual: updateOrCreate tanpa HasUuids cycle di seeder.
                    'id' => (string) Str::uuid(),
                ])
            );
        }
    }
}

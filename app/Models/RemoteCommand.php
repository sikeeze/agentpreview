<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class RemoteCommand extends Model
{
    use HasFactory, HasUuids;

    public $incrementing = false;

    protected $keyType = 'string';

    protected $fillable = ['session_id', 'type', 'status', 'payload', 'idempotency_key_id', 'ttl_seconds', 'dispatched_at', 'executing_at', 'completed_at'];

    protected function casts(): array
    {
        return [
            'payload' => 'array',
            'ttl_seconds' => 'integer',
            'dispatched_at' => 'datetime',
            'executing_at' => 'datetime',
            'completed_at' => 'datetime',
        ];
    }

    public function session(): BelongsTo
    {
        return $this->belongsTo(AgentSession::class);
    }

    public function idempotencyKey(): BelongsTo
    {
        return $this->belongsTo(IdempotencyKey::class);
    }

    public function result(): BelongsTo
    {
        // HasOne disamakan dengan command_results.command_id FK.
        return $this->belongsTo(CommandResult::class, 'id', 'command_id');
    }
}

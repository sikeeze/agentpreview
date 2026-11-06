<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;

class CommandResult extends Model
{
    use HasFactory, HasUuids;

    public $incrementing = false;

    protected $keyType = 'string';

    protected $fillable = ['command_id', 'success', 'output', 'exit_code', 'completed_at', 'idempotency_key_id'];

    public $timestamps = false;

    protected function casts(): array
    {
        return [
            'success' => 'boolean',
            'exit_code' => 'integer',
            'completed_at' => 'datetime',
        ];
    }

    public function command(): BelongsTo
    {
        return $this->belongsTo(RemoteCommand::class, 'command_id');
    }

    public function idempotencyKey(): BelongsTo
    {
        return $this->belongsTo(IdempotencyKey::class);
    }
}

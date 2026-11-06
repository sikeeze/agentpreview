<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\BelongsTo;
use Illuminate\Database\Eloquent\Relations\HasMany;

class AgentSession extends Model
{
    use HasFactory, HasUuids;

    public $incrementing = false;

    protected $keyType = 'string';

    protected $fillable = ['user_id', 'device_id', 'project_id', 'agent_type_id', 'pid', 'status', 'started_at', 'ended_at', 'exit_code', 'last_activity_at', 'error'];

    protected function casts(): array
    {
        return [
            'started_at' => 'datetime',
            'ended_at' => 'datetime',
            'exit_code' => 'integer',
            'last_activity_at' => 'datetime',
        ];
    }

    public function user(): BelongsTo
    {
        return $this->belongsTo(User::class);
    }

    public function device(): BelongsTo
    {
        return $this->belongsTo(Device::class);
    }

    public function project(): BelongsTo
    {
        return $this->belongsTo(Project::class);
    }

    public function agentType(): BelongsTo
    {
        return $this->belongsTo(AgentType::class);
    }

    public function events(): HasMany
    {
        return $this->hasMany(AgentEvent::class, 'session_id');
    }

    public function terminalLogs(): HasMany
    {
        return $this->hasMany(TerminalLog::class, 'session_id');
    }

    public function remoteCommands(): HasMany
    {
        return $this->hasMany(RemoteCommand::class, 'session_id');
    }

    public function approvalRequests(): HasMany
    {
        return $this->hasMany(ApprovalRequest::class, 'session_id');
    }
}

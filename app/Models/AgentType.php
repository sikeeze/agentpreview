<?php

namespace App\Models;

use Illuminate\Database\Eloquent\Concerns\HasUuids;
use Illuminate\Database\Eloquent\Factories\HasFactory;
use Illuminate\Database\Eloquent\Model;
use Illuminate\Database\Eloquent\Relations\HasMany;

class AgentType extends Model
{
    use HasFactory, HasUuids;

    public $incrementing = false;

    protected $keyType = 'string';

    protected $fillable = ['slug', 'name', 'adapter_class', 'version_required', 'capabilities'];

    protected function casts(): array
    {
        return [
            'capabilities' => 'array',
        ];
    }

    public function agentSessions(): HasMany
    {
        return $this->hasMany(AgentSession::class);
    }
}

<?php

use App\Models\Device;
use App\Models\DeviceToken;
use App\Models\PairingCode;
use App\Models\User;
use App\Services\PairingService;

use function Pest\Laravel\actingAs;
use function Pest\Laravel\assertDatabaseHas;

test('user can create a pairing code', function () {
    $user = User::factory()->create();

    $response = actingAs($user, 'sanctum')
        ->postJson('/api/v1/devices/pairing-codes', ['device_name' => 'Laptop-Kantor']);

    $response->assertStatus(201)
        ->assertJsonStructure(['data' => ['pairing_code_id', 'code', 'expires_at']]);

    // Code plain hanya muncul sekali di respons; DB hanya simpan hash.
    $code = $response->json('data.code');
    assertDatabaseHas('pairing_codes', [
        'user_id' => $user->id,
        'code_hash' => hash('sha256', $code),
    ]);
    assertDatabaseHas('audit_logs', [
        'user_id' => $user->id,
        'action' => 'pairing_code.create',
    ]);
});

test('pairing code exchanges code for device and token', function () {
    $user = User::factory()->create();

    $service = app(PairingService::class);
    $created = $service->createCode($user->id);

    $response = actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => $created['code'],
        'device_name' => 'Laptop-Kantor',
        'os' => 'windows',
        'bridge_version' => '0.1.0',
    ]);

    $response->assertStatus(200)
        ->assertJsonStructure(['data' => ['device_id', 'token', 'token_expires_at']]);

    $deviceId = $response->json('data.device_id');
    $plainToken = $response->json('data.token');

    assertDatabaseHas('devices', [
        'id' => $deviceId,
        'user_id' => $user->id,
        'name' => 'Laptop-Kantor',
        'os' => 'windows',
    ]);
    assertDatabaseHas('device_tokens', [
        'device_id' => $deviceId,
        'token_hash' => hash('sha256', $plainToken),
    ]);

    // Pairing code ditandai sudah dipakai.
    assertDatabaseHas('pairing_codes', [
        'id' => $created['pairing_code_id'],
        'device_id' => $deviceId,
    ]);
});

test('pairing code cannot be reused', function () {
    $user = User::factory()->create();

    $service = app(PairingService::class);
    $created = $service->createCode($user->id);

    actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => $created['code'],
        'device_name' => 'Laptop-A',
        'os' => 'windows',
    ])->assertStatus(200);

    // Reuse code yang sama harus ditolak.
    actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => $created['code'],
        'device_name' => 'Laptop-B',
        'os' => 'windows',
    ])->assertStatus(422);

    // Hanya 1 device yang tercipta.
    expect(Device::where('user_id', $user->id)->count())->toBe(1);
});

test('wrong pairing code is rejected', function () {
    $user = User::factory()->create();

    actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => 'ZZZZZZZZ',
        'device_name' => 'Laptop-A',
        'os' => 'windows',
    ])->assertStatus(422);

    expect(Device::count())->toBe(0);
});

test('expired pairing code is rejected', function () {
    $user = User::factory()->create();

    $service = app(PairingService::class);
    $created = $service->createCode($user->id);

    // Paksa kedaluwarsa.
    PairingCode::where('id', $created['pairing_code_id'])->update([
        'expires_at' => now()->subMinute(),
    ]);

    actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => $created['code'],
        'device_name' => 'Laptop-A',
        'os' => 'windows',
    ])->assertStatus(422);

    expect(Device::count())->toBe(0);
});

test('pairing attempts are rate limited', function () {
    $user = User::factory()->create();

    // Route throttle 5 req/menit: 5 percobaan pertama ditolak service (code
    // salah -> 422), permintaan ke-6 ditolak HTTP throttle -> 429.
    for ($i = 0; $i < 5; $i++) {
        actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
            'pairing_code' => 'WRONG'.$i,
            'device_name' => 'Laptop-A',
            'os' => 'windows',
            'bridge_version' => '0.1.0',
        ])->assertStatus(422);
    }

    actingAs($user, 'sanctum')->postJson('/api/v1/devices/pair', [
        'pairing_code' => 'WRONG9',
        'device_name' => 'Laptop-A',
        'os' => 'windows',
        'bridge_version' => '0.1.0',
    ])->assertStatus(429);

    expect(Device::count())->toBe(0);
});

test('user can list and show own devices only', function () {
    $user = User::factory()->create();
    $other = User::factory()->create();

    $mine = Device::factory()->create(['user_id' => $user->id]);
    $theirs = Device::factory()->create(['user_id' => $other->id]);

    actingAs($user, 'sanctum')
        ->getJson('/api/v1/devices')
        ->assertStatus(200)
        ->assertJsonCount(1, 'data')
        ->assertJsonPath('data.0.id', $mine->id);

    actingAs($user, 'sanctum')
        ->getJson('/api/v1/devices/'.$mine->id)
        ->assertStatus(200)
        ->assertJsonPath('data.id', $mine->id);

    // Device user lain tidak bisa diakses.
    actingAs($user, 'sanctum')
        ->getJson('/api/v1/devices/'.$theirs->id)
        ->assertStatus(404);
});

test('revoke device revokes all tokens', function () {
    $user = User::factory()->create();
    $device = Device::factory()->create(['user_id' => $user->id]);
    DeviceToken::factory()->create(['device_id' => $device->id]);

    actingAs($user, 'sanctum')
        ->postJson("/api/v1/devices/{$device->id}/revoke")
        ->assertStatus(204);

    $device->refresh();

    expect($device->revoked_at)->not->toBeNull()
        ->and($device->tokens()->whereNull('revoked_at')->count())->toBe(0);

    assertDatabaseHas('audit_logs', [
        'user_id' => $user->id,
        'device_id' => $device->id,
        'action' => 'device.revoke',
    ]);
});

test('rotate token returns new plain token once', function () {
    $user = User::factory()->create();
    $device = Device::factory()->create(['user_id' => $user->id]);
    $old = DeviceToken::factory()->create(['device_id' => $device->id]);

    $response = actingAs($user, 'sanctum')
        ->postJson("/api/v1/devices/{$device->id}/rotate-token")
        ->assertStatus(200)
        ->assertJsonStructure(['data' => ['device_id', 'token', 'token_expires_at']]);

    $newHash = hash('sha256', $response->json('data.token'));

    // Token lama di-revoke, token baru aktif.
    expect($old->fresh()->revoked_at)->not->toBeNull()
        ->and(DeviceToken::where('token_hash', $newHash)->whereNull('revoked_at')->count())->toBe(1);

    assertDatabaseHas('audit_logs', [
        'user_id' => $user->id,
        'device_id' => $device->id,
        'action' => 'device.rotate_token',
    ]);
});

test('delete device revokes without removing history', function () {
    $user = User::factory()->create();
    $device = Device::factory()->create(['user_id' => $user->id]);
    DeviceToken::factory()->create(['device_id' => $device->id]);

    actingAs($user, 'sanctum')
        ->deleteJson("/api/v1/devices/{$device->id}")
        ->assertStatus(204);

    // Resource tetap ada (historis event utuh), tapi sudah di-revoke.
    expect(Device::find($device->id))->not->toBeNull()
        ->and($device->fresh()->revoked_at)->not->toBeNull()
        ->and($device->tokens()->whereNull('revoked_at')->count())->toBe(0);

    assertDatabaseHas('audit_logs', [
        'user_id' => $user->id,
        'device_id' => $device->id,
        'action' => 'device.delete',
    ]);
});

test('unauthenticated request to devices is rejected', function () {
    $this->getJson('/api/v1/devices')->assertStatus(401);
    $this->postJson('/api/v1/devices/pairing-codes', [])->assertStatus(401);
});

test('pairing requires json accept header', function () {
    $user = User::factory()->create();

    actingAs($user, 'sanctum')
        ->post('/api/v1/devices/pairing-codes', ['device_name' => 'x'], ['Accept' => 'text/html'])
        ->assertStatus(406);
});

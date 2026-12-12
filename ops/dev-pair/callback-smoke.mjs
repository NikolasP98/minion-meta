// Execute with docker exec in a scoped synthetic Gateway container.
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';

const [slot, org, operation] = process.argv.slice(2);
assert.match(slot, /^[ab]$/);
assert.match(operation, /^[a-f0-9]{64}$/);
assert.match(org, /^[a-f0-9-]{36}$/);
const serverId = `item136-s1-${slot}`;
const { gateway: { hubMetrics } } = JSON.parse(readFileSync('/tmp/minion-state/minion.json', 'utf8'));
assert.equal(hubMetrics.serverId, serverId);
assert.equal(hubMetrics.hubUrl, 'http://127.0.0.1:5199');
assert.match(hubMetrics.apiKey, /^[a-f0-9]{64}$/);
const url = hubMetrics.hubUrl + '/api/internal/channels/resolved';
const headers = { authorization: `Bearer ${hubMetrics.apiKey}`, 'x-minion-server-id': serverId };
const allow = await fetch(url, { headers, redirect: 'error' });
const anonymous = await fetch(url, { redirect: 'error' });
const otherSlot = slot === 'a' ? 'b' : 'a';
const wrongIdentity = await fetch(url, {
	headers: { ...headers, 'x-minion-server-id': `item136-s1-${otherSlot}` }, redirect: 'error',
});
assert.equal(allow.status, 200);
assert.equal(anonymous.status, 401);
assert.equal(wrongIdentity.status, 401);
const result = await allow.json();
const projections = result.channels.map(({ accountId, type, orgId }) => ({ accountId, type, orgId }));
assert.deepEqual(projections, [{ accountId: serverId, type: 'telegram', orgId: org }]);
console.log(JSON.stringify({
	operation, slot, path: '/api/internal/channels/resolved', authorized: allow.status,
	anonymous: anonymous.status, mismatchedIdentity: wrongIdentity.status, projections,
}));

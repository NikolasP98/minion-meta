// Run from the pinned Hub checkout inside the fixture namespace.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import { createRequire } from 'node:module';

const resolve = createRequire('/app/package.json').resolve;
const { default: postgres } = await import(resolve('postgres'));
const { sealSecret } = await import('/app/node_modules/@minion-stack/db/dist/crypto.js');
const { QA_PASSWORD } = await import('/app/scripts/qa/seed/ids.ts');

const target = JSON.parse(fs.readFileSync('/bridge/target.json', 'utf8'));
assert.equal(target.project, 'minion-hub-item136-s1');
const db = new URL(process.env.SUPABASE_DB_URL);
assert.equal(db.origin, 'null');
assert.equal(db.hostname, '127.0.0.1');
assert.equal(db.port, '54422');
assert.equal(db.pathname, '/postgres');
assert.equal(process.env.PUBLIC_SUPABASE_URL, 'http://127.0.0.1:54421');
assert.equal(process.env.TURSO_DB_URL, 'file:./data/qa/minion_hub.db');

const sql = postgres(db.href, { max: 1 });
try {
	const slots = [
		{ slot: 'a', port: 18891, slug: 'qa-business', other: 'qa-organization-roles',
			id: 'b5f1cbe3-1360-4000-8000-000000000001' },
		{ slot: 'b', port: 18892, slug: 'qa-organization-roles', other: 'qa-business',
			id: 'b5f1cbe3-1360-4000-8000-000000000002' },
	];
	const fixtures = await sql.begin(async (tx) => {
		const [identity] = await tx`select system_identifier::text as id from pg_control_system()`;
		assert.equal(identity.id, target.sqlSystemIdentifier);
		const result = [];
		for (const { slot, port, slug, other, id } of slots) {
			const [member] = await tx`
				select o.id as org, p.id as actor, u.email
				from organizations o join organization_members m on m.organization_id = o.id
				join profiles p on p.id = m.profile_id join auth.users u on u.id = p.id
				where o.slug = ${slug} and p.role != 'admin'
				and not exists (
					select 1 from organization_members om join organizations oo on oo.id = om.organization_id
					where om.profile_id = p.id and oo.slug = ${other}
				)
				order by p.id limit 1
			`;
			assert.ok(member, `no disjoint synthetic actor for ${slug}`);
			const legacyId = `item136-s1-${slot}`;
			const token = fs.readFileSync(`/bridge/token-${slot}`, 'utf8').trim();
			assert.match(token, /^[0-9a-f]{64}$/);
			const sealed = sealSecret(token);
			await tx`
				insert into gateway (id, legacy_server_id, org_id, name, url, token_ciphertext, token_iv, auth_mode, channel)
				values (${id}, ${legacyId}, ${member.org}, ${legacyId}, ${`ws://127.0.0.1:${port}`},
					${sealed.ciphertext}, ${sealed.iv}, 'token', 'dev')
				on conflict (id) do update set token_ciphertext = excluded.token_ciphertext, token_iv = excluded.token_iv
			`;
			await tx`update user_gateway set is_default = false where profile_id = ${member.actor}`;
			await tx`insert into user_gateway (profile_id, gateway_id, is_default)
				values (${member.actor}, ${id}, true)
				on conflict (profile_id, gateway_id) do update set is_default = true`;
			await tx`
				insert into channels (id, tenant_id, gateway_id, account_id, type, label, enabled)
				values (${legacyId}, ${member.org}, ${id}, ${legacyId}, 'telegram', ${legacyId}, false)
				on conflict (id) do nothing
			`;
			assert.match(member.email, /@qa\.minion\.test$/);
			const { email, ...publicMember } = member;
			result.push({ ...publicMember, email, gateway: id, slot, account: legacyId, port });
		}
		assert.notEqual(result[0].org, result[1].org);
		assert.notEqual(result[0].actor, result[1].actor);
		return result;
	});
	for (const { slot, email } of fixtures) {
		const path = `/bridge/login-${slot}.json`;
		fs.rmSync(path, { force: true });
		fs.writeFileSync(path, JSON.stringify({ identifier: email, password: QA_PASSWORD }), {
			flag: 'wx', mode: 0o600,
		});
	}
	console.log(JSON.stringify({ project: target.project, fixtures: fixtures.map(({ email, ...rest }) => rest) }));
} finally {
	await sql.end();
}

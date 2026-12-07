# Implementation plan — one native custom page

**Feature** [spec 164](spec.md) | **Source** [pinned map](research.md) | **Contract** [ports and boundaries](contracts/page-runtime.md)

## Technical context

Hub SvelteKit/Svelte 5 with Bun. PostgreSQL and scoped Drizzle transaction, Supabase browser session, Paraglide, shared Hub primitives. The proposal adds a narrowly typed document store since the element table cannot represent empty pages and legacy clients can write into any legacy page key. Reuse the compiled dataset path, existing block validation and shared controls. Reuse assistant turn/lease registration, not the legacy mutation tools.

## Constitution check

I–II are covered by this draft, source map, contract and acceptance criteria. III is a slice branch against Hub master and a separate draft meta PR against dev. IV retains design governance, translated UI, an explicit route manifest, scoped routes and runtime/provider gates. V requires independent review and owner spec approval before Hub implementation because the migration, org-scoped persistence and execution boundary are in scope. Approval remains pending. No unchecked production operation is authorized.

## S1 files and sequence

1. **Document** — add a single RLS-scoped custom_pages table and corresponding schema/seed parity code, as an expand-only migration. Use org_id, page UUID, creator, title, nonnegative revision, JSON document and times. Grant only required app role operation(s); no DELETE endpoint. Initial document is empty. CAS UPDATE includes org, page and revision. An unsuccessful CAS distinguishes an in-scope conflict from a missing/other-org page without leaking existence. Avoid any DDL or DML against legacy rows. Do not execute SQL in the dispatched workspace.
2. **Wire contract** — add io types/parsers in src/lib/custom-pages and server implementation in src/server/custom-pages. Validate against the existing dataset and field registry. Keep references acyclic in the small S1 mapping, cover duplicate/missing ports, and include bounded row status. Reuse runQuery for committed table loads/actions. Route query specs come only from committed metadata, with selected-value filtering in the client over the bounded result. Server route actions do not accept arbitrary queries.
3. **Authoring** — add /home/pages collection and UUID detail under the Organization shell. Add the route guard/manifest and API write prefix if a separate API is used. Use an accepted-run scoped draft tool, owned by the mounted page and disposing on navigation/org switch. Integrate staged definition validation, inspectable binding summary, same renderer preview, and a human-only Apply or Discard UI. Use the existing assistant entrypoint; no new agent builder. Wrap navigation, tool and refresh messages in Paraglide. Use existing PageShell, Select, DataTable and Button, keeping shared registries and component implementations unchanged unless separately coordinated.
4. **Compatibility** — retire the visible Sandbox while preserving route redirects and legacy HTTP/MCP. Build read-through legacy index/preview with old typed wiring; split out or reuse a typed read-only composition from SyncedPage with no code, Edit mode or bridge listeners. Preserve library and exact source in authorized attachment. Do not remount ElementFrame for inert legacy content. Inventory aliases and saved landings through synthetic input before final redirect.
5. **Qualification** — targeted contract/unit and mounted tests, browser fixture with the real client renderer and accepted synthetic tool flow, trusted keyboard events and captured narrow/desktop evidence. Confirm master pin with git ls-remote before qualification. Check component manifest/baseline against that base. Run design, tokens, a11y, i18n, check/test/build only on this checkout, serializing heavyweight checks. Production deploy/migration and real model calls are excluded. CI may independently qualify the committed implementation under the repository's safe test contract, subject to no production side effects.

## E2E quickstart

1. Use the synthetic profile and create “Catalog review” at /home/pages. Reload to see revision 1 and no components.
2. Inject a valid model tool result through the ordinary accepted-turn dispatcher, with no real model/network operation. Open the preview, verify component addresses, then Apply. Reload and assert revision 2 and the same addresses.
3. Select Supplies using Tab, keyboard menu and Enter. Verify the Table changes, the zero action count remains, and Clear restores all currently loaded fixture rows. Press Refresh using the keyboard. Verify one authenticated server handler/provider invocation and the expected changed row set. Repeat with the refused dataset, stale page and failure/retry cases.
4. Open the legacy index and compare components, original IDs and source attachment with pre-change fixtures. Verify historical typed filters still connect, and the browser DOM has no custom frames on this route. The old URL redirects to the new index. HTTP and MCP tests still pass.

## Independent review and release boundaries

Review standards (access rules, components, code ownership, generated output, tests) and spec (scope, compatibility, stable ports, lifecycle) separately. Keep the draft states honest and surface the evidence to Home. Hub and meta PRs stay draft. Merge/deploy and any production migration remain owner-controlled.

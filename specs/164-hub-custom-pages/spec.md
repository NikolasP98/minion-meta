# Feature Specification: Custom pages

- **Feature branch** feat/item-96-custom-pages (Hub)
- **Created** 2026-12-07
- **Status** Draft for independent review and owner approval.
- **Input** Item 96, replacing the visible Sandbox with editable empty pages and bounded client/server behavior.

## AS-IS

At Hub c714630e96775bf7c67c1a16d60d1070457a782c, the visible Sandbox runs the default page key, sandbox_elements infers nonempty named pages, filter connections use variable names, and the assistant writes elements immediately. The current preview tool samples data rather than staging changes. See the [source map](research.md) for anchors, access, API and execution details.

## TO-BE and acceptance stories

### US1 — Create a genuinely empty page and apply an agent draft (P1)

As a user with the existing Sandbox capability settings:manage, I open Organization → Custom pages at /home/pages and create a blank titled page. It has no seed/sample components and reopens as empty. On /home/pages/[id] I can ask ordinary assistant chat for an inventory of catalog products by category. A page-scoped assistant tool stages a validated draft with a Select, Table and Refresh Button. I can operate the draft using already loaded or synthetic preview rows. I apply it explicitly, or discard it without changing the saved page. Applying against a changed version shows a conflict and leaves the current page intact. Staging or acting in one route or organization cannot change another.

### US2 — Wire component state and call a backend action (P1)

On the saved page, choose a category. The named Select's value filters the Table from the currently loaded rows, so clearing it restores those rows without a network call. Activate Refresh by keyboard. The visible loading state resolves to refreshed rows in the same Table, still filtered, or a retryable error retaining the last good data. The action reads live data through the current viewer's data permissions. A page author cannot grant a viewer broader access, post business data, supply a provider URL, or run code with server credentials.

### US3 — Find a legacy page without reviving the old canvas (P1)

Existing /sandbox page URLs redirect to /home/pages. Legacy default and arbitrary named groups are readable through the replacement with their typed elements, original UUIDs, layout, and recorded connections. Archived custom elements retain exact source bytes under the existing admin permission, but the replacement never instantiates their frames or sends their source to preview/render. Preserve the separate private/published library rules. Legacy HTTP and MCP clients continue to read and write their existing namespace. No rebasing legacy writes on the new page document and no copy/drop operation.

## DELTA and requirements

| ID | Transition | Primary proof |
| --- | --- | --- |
| FR-01 | Create and list org-scoped page metadata at the chosen canonical path. Do not treat a nav alias or an empty legacy query as a persisted page. | Blank create, reload, cross-org not found, missing page 404. |
| FR-02 | Stage a strict, component-addressed page definition via ordinary page-scoped assistant tools. Drafts are tab-memory only. Page and revision come from the active page lease, and a late tool result cannot stage into a different page or turn. Commit increments one version through compare-and-swap, with no draft provider access. | Real accepted tool dispatch with synthetic tool result, no write until Apply, discard, stale version 409, renamed component retains ID. |
| FR-03 | Select changes write local value. The Table reads it through a validated filterEq binding. There is no auto-run action from a selection. A Button exposes press, and its binding calls a committed dataset.read action. Table renders the returned rows. | No request on selection, a deliberate button click reaches actual action dispatch, and changed fixture rows render under the existing filter. |
| FR-04 | Publish no new authority. Page loads, creation, validation, commit and execution require current org context and settings:manage. The action resolves the committed definition and the current viewer. The existing provider enforces module view, owner scope, masking, tenant RLS and bounded query grammar. | Route/service contract tests and denied/no-provider assertions. Allowed and denied executions against synthetic local/CI data. |
| FR-05 | Retire only the human route and remove old assistant discovery. Keep legacy APIs, MCP eligibility, keys, library visibility and ordering. Archive non-library groups by read-through and expose source in a separate authorized download response. | Synthetic typed/raw rows preserve original IDs/spec and code bytes. Library stays private or shared as before. Redirect never returns old renderer. Route/nav/gateway map tests. |
| FR-06 | Use existing Hub controls, translated chrome and visible keyboard focus. Announce status, keep selection and last good rows on a failed refresh, and ignore stale/aborted results on page, version or tenant change. | Named/keyboard pattern test, native browser interaction, stale response test, 390px evidence and design/a11y gates. |

## Invariants and assumptions

- Retain the capability already used to author/read Sandbox. Retain all existing role grants. Apps being available to all orgs does not grant data access. The separate manager-and-up rule applies to future app-template copies, not these freeform pages.
- Account/organization changes reset client page values and drafts. Page UUIDs and page-local immutable component IDs are addresses, not credentials. Revision is a commit sequence, not archived version history.
- Strict JSON describes components and closed-set typed expressions. No custom JS/HTML/CSS, SQL, arbitrary URLs, fetch, navigation, or credential binding in the new definition. Rich legacy code remains exportable, not live.
- Local filtering only covers the bounded displayed result. Show the result cap when known. Do not claim it filters the entire dataset when truncated.
- User-visible author and service failures use existing response/error conventions without rendering provider internals. AGENTS.md requires owner approval before implementation of this data/security slice and at merge.

## Out of scope

Durable collaborative drafts, history/rollback, page deletion, page sharing and delegation, arbitrary business rules or writes, all 93 catalog components, app-template copies, changes to plan rules, SQL execution in this dispatch, or decommissioning old clients.

## Verification

1. Synthetic browser user creates blank → supplies fake assistant tool turn through real dispatch → previews → applies → reloads. Verify component IDs and version. Repeat with discard and stale commit, including a route switch mid-turn.
2. Keyboard opens Select, chooses a category and confirms Table changes with no request. Keyboard invokes Refresh. Verify provider result replaces rows, selection stays intact and loading completes. Repeat on refusal and retry, while checking no focus loss.
3. Exercise current-user, wrong-org, no page capability, no dataset capability, masked fields and stale-version boundaries. Use fixture-only local/CI evidence. Avoid any live model calls or messages.
4. Compare synthetic legacy snapshots before/after by page key, ID, source byte content, positions, settings and library visibility. Check legacy API/MCP probes. Ensure /sandbox does not return the old app even with aliases/locale variants. See [compatibility inventory](research.md).

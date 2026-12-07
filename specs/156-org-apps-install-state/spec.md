---
status: approved
verdict: approved
created: 2026-11-28
updated: 2026-12-06
repos: [minion_hub]
tags: [data, logic]
source_proposal: 2026-11-26-hub-apps-clinic-package
source_item: P1
---

# Feature Specification: Which apps an org has added (Apps program P1)

**Feature Branch**: Planned hub branch `feat/156-org-apps`; hub PR base `master` (repo-policy row `minion_hub`).

**Created**: 2026-11-28

**Status**: Approved, pass 2 (after EGM design review, report in meta `.local/egm/2026-11-28-org-apps-p1/`). The owner approved the program on 2026-11-28 (proposal `2026-11-26-hub-apps-clinic-package`) and this slice on 2026-12-06 ("Yes, approve and build"). Tagged **data** because it adds a record and backfills every org. The owner merges the PR. The production dry-run was not approved.

**Input**: Owner (verbatim, 2026-11-26/28): "a new org essentially has 1 page (agent chat page) and the user would go to the marketplace (rebrand to "apps" …) the user installs the "Clinic" package" · "Start with Finances, Inventory, POS/Sales, Scheduling, Team, Marketing/CRM" · "All orgs inherently have all modules, just unlocked via what UI they decide to pull." · "No uninstall, just remove the UI."

This slice only lays the record and the rule. **Nobody sees any change.** The Apps page (P2) and the chat-only start for new orgs (P3) come after.

**Words used here.** *App*: a named group of modules whose pages an org can add to its hub. *Clinic*: the first app. *Extras*: an unlisted app holding the modules that exist today but are not in Clinic's first list, so existing orgs keep them. *Module switch*: the existing per-module on/off in Settings → Modules.

## AS-IS (hub master `9eca9db2`, read 2026-11-28)

| Fact | Anchor |
|---|---|
| Whether a module's pages open is decided in one place from the module manifest, the org's kind and its module switches; an absent switch means "on". The same rule hides navigation entries. | `src/lib/modules/availability.ts:42-132,210-222` (`MODULE_MANIFEST`, `isModuleAvailable`); `src/lib/access/can.svelte.ts:98-116` |
| The rule runs on authenticated app pages only; paths with no manifest entry always pass. | `src/hooks.server.ts:451-488`; `src/lib/modules/route-guard.ts:75-82` |
| The same check already accepts an optional list of plan features: when the list is absent, nothing is checked, and a failed lookup resolves to "everything", so the UI is unchanged. | `route-guard.ts:65-66,76-77`; `hooks.server.ts:472-473` |
| Module ids today: crm, finances, ads (`/socials`), sales, support, scheduling, memberships, team (`/team` and `/settings/team`), pulse, pos, stock, workforce, plus the composite pos-appointments. | `availability.ts:42-132`; `src/lib/modules/stock/facts.ts` |
| Module switches are read once per request (cached 5 min) and passed to pages as layout data. | `src/server/services/modules.service.ts:13-27`; `src/routes/(app)/+layout.server.ts:337-339` |
| Creating an org installs nothing module-related, and orgs are created through more than one code path. | `src/server/services/organization-provision.service.ts:301-386`; `src/server/services/organization-bootstrap.service.ts:82` |
| Database changes are applied during the production build, while the previous version is still serving. | `scripts/db-migrate.ts:12-20,59-65` |
| Team members under Settings belong to the `team` module, which is hidden for personal orgs. | `availability.ts:90-93`; `src/lib/modules/route-guard.test.ts:91` |
| A per-org table whose rows cannot be read for any reason returns nothing rather than failing. Plans already resolve an outage to "everything" for pages: "A paying org is never demoted by an outage in the UI path". | `supabase/migrations/20261029100000_org_entitlements.sql:35-42`; `src/server/services/entitlements.service.ts:96-104` |

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Every existing org keeps exactly what it has (Priority: P1)

After this ships, a staff member, manager or admin at any existing org (FACES, the MINION org, personal orgs) opens the hub and finds the same navigation and the same pages as the day before.

**Why this priority**: This slice changes a rule every page goes through; the only acceptable visible result is none.

**Independent Test**: For each existing org and each role, compare the list of navigation entries and the open/blocked result of every app page before and after.

**Acceptance Scenarios**:

1. **Given** any existing org, **When** the slice is live, **Then** the org is recorded as having Clinic and Extras, and its navigation and page access are identical to before for every role.
2. **Given** an org with a module switched off in Settings → Modules, **When** the slice is live, **Then** that module is still off, and the others still on.
3. **Given** a personal org, **When** the slice is live, **Then** it still hides the modules personal orgs hide today, and it is also recorded as having Clinic and Extras.

---

### User Story 2 — A module shows only when its app was added (Priority: P1)

The hub knows which app each module belongs to. A module that belongs to an app opens and appears in navigation only for orgs that have that app. This cannot be seen yet — every org has both apps — but it is the rule the Apps page (P2) will act on.

**Why this priority**: It is the one behavior later slices build on, and it must be proven before anything is allowed to remove an app.

**Independent Test**: In a test org, take Clinic away directly in the record: its modules leave the navigation and their pages do not open; put it back and everything returns.

**Acceptance Scenarios**:

1. **Given** a test org without Clinic, **When** a member opens the hub, **Then** no Clinic module is in the navigation and each Clinic page is "not found", while chat, Settings (including team members), My account and the platform pages still open.
2. **Given** that org, **When** Clinic is recorded again, **Then** every page and navigation entry returns, with its data, switches and settings as they were.
3. **Given** an org without Clinic, **When** its public booking link is opened, a reminder is due, or the assistant is asked about a customer, **Then** each works exactly as before (pages only — nothing else is tied to the app).
4. **Given** an org with Clinic but with POS switched off in Settings → Modules, **When** a member opens the hub, **Then** POS is still hidden (both conditions must hold).

---

### User Story 3 — New orgs are unchanged for now (Priority: P2)

An org created after this ships still gets every module, exactly as today, because it is recorded with both apps when it is created. (P3 changes this once the Apps page exists.)

**Independent Test**: Create an org through the normal flow; it has Clinic and Extras and shows what a new org shows today.

**Acceptance Scenarios**:

1. **Given** a newly created org, **When** creation finishes, **Then** it is recorded with Clinic and Extras, and creating it again (a retry) does not fail or duplicate anything.

### Edge Cases

- The record cannot be read (database hiccup): pages and navigation stay as if every app were added, and the failure is logged. Nothing is hidden because of an outage.
- The record comes back **empty** for an org. In this slice every org has both apps, so an empty answer is always a fault: it is treated like an unreadable record (nothing hidden, failure logged). P3 retires this rule when an org can truly have no app.
- An org is created while the previous version is still serving, or right after a rollback, or through any creation path: the database itself records both apps the moment the org row is created, so no path can miss it.
- A module that belongs to no app (workforce, pulse, team members under Settings): never affected by apps.
- POS appointments needs both POS and Scheduling: it follows Clinic through them.
- An unknown app name in the record: ignored.
- The record is cached like module switches; a change must show within the same time a module switch change shows today.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST record, per org, which apps it has added, with who added each and when.
- **FR-002**: The system MUST define two apps: **Clinic** — finances, inventory, POS (with POS appointments), sales, scheduling, team, CRM and marketing (socials/ads); and the unlisted **Extras** — memberships and support.
- **FR-003**: When this ships, every existing org (business and personal) MUST be recorded as having Clinic and Extras; filling the record MUST be safe to repeat.
- **FR-004**: Creating an org by any path MUST record Clinic and Extras for it in the same step as the org itself, safely on retry.
- **FR-005**: A module that belongs to an app MUST be available (navigation and pages) only when the org has that app **and** the existing conditions hold (org kind, module switch, plan). A module that belongs to no app MUST be unaffected.
- **FR-006**: Team members under Settings MUST stay available whether or not an org has Clinic; the existing rule that hides it for personal orgs still applies.
- **FR-007**: Whether an org has an app MUST affect navigation and pages only. Data, APIs, public booking pages, reminders, automations and the assistant's abilities MUST NOT depend on it.
- **FR-008**: If the record cannot be read, or comes back empty for an org, the system MUST behave as if every app were added and MUST log the failure.
- **FR-011**: The module switches an org has (what Settings → Modules shows and what other features read) MUST be identical with or without an app; having no app never turns a switch off.
- **FR-012**: The record MUST be changeable only by the system in this slice (the fill, org creation, and an internal operation used by tests and by P2), and a change MUST take effect for members within one minute.
- **FR-013**: Every module MUST be assigned to exactly one app or be explicitly listed as belonging to none; adding a module without doing either MUST fail the build.
- **FR-009**: Module switches and Settings → Modules MUST keep their current meaning and behavior.
- **FR-010**: This slice MUST NOT offer any way for a user to add or remove an app (P2), and MUST NOT change what a new org sees (P3).

### Key Entities

- **App**: name, the modules it brings, whether it is listed in Apps (Clinic) or unlisted (Extras). Defined in the product, not edited by orgs.
- **Org app record**: org, app, who added it (empty when the system did), when.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every module, every org kind (business, personal, unknown) and every module-switch state, the availability answer with both apps recorded equals the answer today (exhaustive automated comparison; zero differences).
- **SC-002**: After the fill, 100% of existing orgs have both apps recorded, and running the fill a second time changes nothing.
- **SC-003**: In a test org without Clinic, 100% of Clinic module pages are blocked and absent from navigation, the module-switch answers are unchanged, and the non-page readers (API module checks, the assistant's module list, scheduling/stock flags) return what they returned with Clinic.
- **SC-004**: With the record unreadable or empty, a member sees the same navigation and pages as normal, and the failure is logged with the org.
- **SC-005**: The check adds at most one small read per page request, run alongside the existing ones, and no measurable page slowdown (budget: under 5 ms added at the median on the QA stack).
- **SC-006**: Read with the hub's own database role, an existing org's record returns both apps (a database test that also proves the access rules are right).

## Alternatives considered

1. **Change module switches so "absent" means "not added".** Rejected in the proposal: many readers, several modules have no switch, and it would gate APIs too.
2. **Treat an unreadable record as an error page.** Rejected: apps decide only which pages show; an outage must not take a clinic's pages away. Plans already resolve outages this way for pages.
3. **Write the record from org-creation code.** Rejected: more than one creation path exists and the previous version keeps serving during a release; the database recording it at org creation covers every path.
4. **Tie each module to its app inside the module's own definition.** Rejected for now: one module is defined through a different mechanism; a single list with a build-time completeness check is simpler and safer.

## Risks & mitigations

- **Clinic vanishing for a live org** (empty or unreadable record) → FR-008 treats both as "everything", with a log; SC-006 proves the record is readable by the hub's role before release.
- **A creation path missing the record** → recorded by the database at org creation (FR-004).
- **Mixed versions during release** → the record uses its own cache entry, separate from module switches.
- **Rollback** → removing the one availability condition restores today's behavior; the record can stay.

## Assumptions

- "Sales" stays its own module inside Clinic; "Marketing" means the socials/ads module; "Inventory" is the stock module.
- Memberships and support are not in the owner's first list for Clinic, so existing orgs keep them through Extras and new orgs (from P3) will not get them until they are assigned to an app. Overview is not a managed module today and is not changed in this slice (P3 decides how a new org's landing works).
- Platform pages (workforce, sessions, reliability and the like) and their plan rules are not changed.
- Org admins will add and remove apps in P2; in this slice only the fill, org creation and an internal operation write the record.
- Moved to P2 because they only matter once an app can be removed: showing switches for hidden modules in Settings → Modules, links from system agents to hidden pages, refreshing navigation right after add/remove, and the listed/unlisted flag in the Apps page.
- Tagged **data**: owner approval of this spec before code, and owner merge (constitution Principle V).

## Out of Scope

The Apps page, the Marketplace rename and any add/remove control (P2); new orgs starting with the chat only (P3); page copies and templates (E1–E4); changing plan rules; gating anything other than navigation and pages.

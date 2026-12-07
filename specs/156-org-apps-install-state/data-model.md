# Data model — spec 156

## `public.org_apps`
| Column | Type | Rules |
|---|---|---|
| `org_id` | uuid | FK `organizations(id)` on delete cascade |
| `app` | text | no CHECK; unknown names ignored by the reader |
| `added_by` | uuid null | null = the system (fill, trigger) |
| `added_at` | timestamptz | default `now()` |
Primary key `(org_id, app)`. RLS enabled + forced; select/insert/delete policies on `org_id::text = current_setting('app.current_org_id', true)`; grants to `app_ledger` only.

## App definitions (code, `src/lib/modules/apps.ts`)
`clinic` → finances, stock, pos, sales, scheduling, team, crm, ads. `extras` → memberships, support. No app → workforce, pulse, teamSettings, posAppointments (follows pos + scheduling).

## Derived per request
`locals.orgApps: readonly string[] | undefined` (undefined = not checked) → layout data `orgApps` → `ModuleAvailabilityContext.apps`.

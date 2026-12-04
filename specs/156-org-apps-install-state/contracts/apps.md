# Contract — spec 156
```ts
// src/lib/modules/apps.ts
export const APPS: { clinic: readonly ModuleId[]; extras: readonly ModuleId[] };
export const NO_APP_MODULES: readonly ModuleId[];
export function appOfModule(id: string): 'clinic' | 'extras' | null;

// src/lib/modules/availability.ts
type ModuleAvailabilityContext = { kind; moduleStates; apps?: readonly string[] }; // absent = not checked

// src/server/services/org-apps.service.ts
export function listOrgApps(ctx: CoreCtx): Promise<readonly string[] | undefined>; // undefined on error or empty (P1)
export function setOrgApp(ctx: CoreCtx, app: string, present: boolean, addedBy?: string): Promise<void>; // internal
```
No HTTP surface in this slice.

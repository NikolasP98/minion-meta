# Implementation Plan: Hub IME, touch and focused Escape

**Branch**: meta `fix/hub-ime-touch-escape`; Hub `fix/ime-touch-escape`
**Date**: 2026-12-06 UTC
**Spec**: [spec.md](spec.md)

## Summary

Implement D-01/D-02/D-03 in one Hub interaction-contract slice and a linked
meta specification PR. The three stories are independent test groups; their
combined shared-helper/assistant qualification is one release candidate. Profile
D-04 separately without committing a speculative virtualizer change.

The owner requires validation before any new PR, so draft-PR creation is delayed
until complete local qualification. This overrides the usual early draft-PR
timing, not the remaining SDLC stages. New merges remain outside authorization.

## Technical Context

- Language: strict TypeScript, Svelte5 runes/attachments; ESM fixture runners.
- Dependencies: existing TanStack Svelte hotkeys, shared packaged Button/Input,
  installed Playwright1.65.0, Vite, Vitest and current app.css/token contract.
- Storage: none added; business transports remain synthetic and intercepted.
- Platform: Hub web components, Chromium158.0.8127.18/Firefox159.0/WebKit27.2.
- Testing: fresh failing actual-component contracts, focused mounted/unit checks
  where useful, full three-engine qualification plus original87 matrix, full CI.
- Local runtime: installed Node22 matching CI's major, Bun as Hub package manager;
  heavy gates/reviewers run sequentially, task-local memory caps where available.
- Performance: no invented improvement threshold. D-04 separates first/warm
  samples and layout/main-task attribution before deciding whether a fix exists.

## Constitution Check

1. Spec before code: current spec and fresh baseline exist; complete this plan,
   tasks and two-pass independent review before any product edit.
2. Observable AS-IS/TO-BE/DELTA: spec160 maps each family to an actual-browser
   counterfactual. Private baseline records confirm current failures in all3 engines.
3. Isolation: existing isolated workspace, preserved release branches, fresh Hub
   master `e5cef83c` and meta dev `e5dfdf14`; explicit file staging only.
4. UI gates: semantic tokens/shared primitives, no new string/API/route/nav item;
   no new RBAC or translation surface. Run existing design/token/a11y gates.
5. Security/data scope: no auth/RBAC/schema/data mutation changes. Production
   remains read-only; new PR merges require owner action.
6. Open items: retain original TODO/proposal links until each defect is proven
   fixed. Any residual known implementation gap gets exact-site TODO(handoff)
   and a proposal entry before final delivery. A diagnostic limitation is labeled.

## Project Structure and write boundary

All paths below are relative to `minion_hub/` unless marked meta. No dependency,
token value, app.css floor, native form or broad global hotkey rewrite is allowed.

| Action | Exact path | Responsibility |
| --- | --- | --- |
| Create | `src/lib/hotkeys/composition.ts` | Pure composing-Enter predicate. |
| Modify | `src/lib/hotkeys/index.ts` | Export predicate; guard both submit attachments before engine default handling. |
| Modify | `src/lib/components/my-agent/ChatInput.svelte` | Early Enter guard before menu/send; use guarded Mod attachment for capture. |
| Modify | `src/lib/components/ai/AiPromptInput.svelte` | Early composing Enter guard before parent Enter hook; retain ordinary parent/default-prevented semantics. |
| Modify | `src/lib/components/ai/AiSources.svelte` | Lower only compact min-height specificity. |
| Modify | `src/lib/components/ai/AiToolCall.svelte` | Same, preserving no-detail state. |
| Modify | `src/lib/components/ai/AiSteps.svelte` | Same, preserving intrinsic fine26px layout. |
| Modify | `src/lib/components/layout/floating-assistant-modal.ts` | Optional root-aware Escape gate after fresh suspension check. |
| Modify | `src/lib/components/layout/FloatingAssistant.svelte` | Supply root only at Escape binding. |
| Modify | `src/lib/components/layout/floating-assistant-modal.test.ts` | Preserve existing authority/options tests; add useful focus cases if its DOM seam supports them. Native modal proof stays browser-based. |
| Create | `tests/fixtures/modern-web-deeper/App.svelte` | Actual composers/disclosures/native dialog+sheet/assistant fixture modes. |
| Create | `tests/fixtures/modern-web-deeper/TransportHosts.svelte` | Actual helper consumers with synthetic host state/callbacks, where their rendered seam is needed. |
| Create | `tests/fixtures/modern-web-deeper/main.ts` | Shared theme/app.css; intercepted fetch and isolated mount. |
| Create | `tests/fixtures/modern-web-deeper/globals.d.ts` | Typed `__deeperFixture`, counters and request records; avoid existing five-fixture global names. |
| Create | `tests/fixtures/modern-web-deeper/build.mjs` | Capture source identity/diff/hashes; build to caller-supplied private output. |
| Create | `tests/fixtures/modern-web-deeper/verify.mjs` | Real input, synthetic IME and transport assertions; strict3-engine result receipt. |
| Create | `tests/fixtures/modern-web-deeper/qualification.mjs` | Fixed required case/engine pairs; diagnostic filters never qualify. |
| Create | `tests/fixtures/modern-web-deeper/qualification.test.mjs` | Reject missing engine/case, duplicate, unexpected, error, failed result and filtered run. |
| Create | `tests/fixtures/modern-web-deeper/README.md` | Reproducible setup/commands, evidence limits and transport/voice isolation. |

Meta changes: feature160 spec/plan/tasks/research/data-model/quickstart/contracts
and quality checklist; top-level spec160 stub and review sidecar; implementation
continuation in the existing deeper proposal; generated spec/proposal indexes;
Spec Kit feature selection if tracked. Private baselines, reviewer reports,
screenshots, traces and release report remain under `.local/`, never public.

## Detailed Implementation Plan

### Phase 0 — Review and baseline custody

The fresh baseline at Hub `e5cef83c` confirms all3 families in all3 engines.
Fine-pointer heights are24/24/26; narrow coarse heights are24/24/26 against44
for the reference Button. Firefox uses native pointer/narrow floor because
its touch emulation is unavailable. ContactChat attempts one synthetic POST
per confirmation ordering. Ordinary Dialog Escape closes the assistant first.

Use sequential real EGM Stage9 Codebase Details and Implementation Readiness
reviewers on this detailed range and the explicit source reading list. A separate
spec/standards review checks requirement coverage. Run at most two rounds per
finding; record accepted, addressed, contested or open outcomes. No parent
transcript or memory is supplied; host instruction-file exclusion is unverified.

### Phase 1 — Regressions run red before product changes

Create the fixture/runner/qualifier files first. Modes mount actual components;
counter state and injected service responses belong only to the fixture. Reuse
the original fixture's inert reactive voice module and SvelteKit/env stubs;
do not restore a real voice module, call backend or connect a gateway.

`main.ts` replaces fetch before mounting and logs method/URL plus synthetic
payload counters. Return deterministic synthetic responses; no request leaves
the fixture. The browser context denies non-fixture origins and WebSocket
connections; microphone/call functions throw if accidentally invoked. Ordinary
ContactChat send gets one intercepted POST, so zero-confirmation transport is
paired with a positive normal-input counterfactual.

The runner uses caller-provided build/evidence directories, immutable head/diff
and source hashes, loopback-only ephemeral static hosting and one engine at a
time. Missing engines are errors. An engine/case filter is diagnostic only.
Keep errors/unavailable/missing/duplicate/unexpected pairs in the receipt and
exit nonzero unless the complete fixed matrix passes. No production cookie,
credential, business data or live transport is used. Always close owned contexts,
browser and static server in finally; never stop shared browsers.

Fixed case families (each required in every engine):

- D1 bare attachment, Ctrl Mod attachment, emulated Mac Mod attachment, ChatInput
  closed/open suggestions and capture, AiPromptInput idle/streaming/parent hook,
  ContactChat optimistic transport, native forms/modifiers, and every shared
  helper caller binding. Assertions include both IME orderings, no semantic
  callback/queue/request and no earlier preventDefault/stopPropagation.
- D2 dimensions/activation at320 and390, fine1440 density, no-detail tool state,
  AppViewport density inheritance and actual transcript/assistant hosts. Measure
  control bounds separately from allowed scroll overflow and verify aria-expanded.
- D3 ordinary Dialog and Sheet, both opening/closing orders, focus inside/outside
  the assistant, page Escape, Mod+J, nested ordinary overlays, authority immediate
  and settled suspension, popover/selector fallback and native focus redirects.

Register the exact case names in qualification.mjs when writing the runner;
their Cartesian product with3 engines is the only qualifying set. Policy tests
and live negative CLI runs prove that subsets/missing engines cannot pass.
Preserve the failing pre-fix receipt and source patch; this red run must execute
the TO-BE assertions rather than simply label old observations a passing test.

### Phase 2 — D-01 composition boundaries

Create `isComposingEnter(event: KeyboardEvent): boolean`: return true only when
key is Enter and either isComposing is true or keyCode is229. Import this pure
predicate through the hotkey barrel where needed; no global engine patch.

For both `submitOnEnter` and `submitOnModEnter`, create the same guarded callback
wrapper, preserving callback event/context arguments. Set engine options to
ignoreInputs:false, preventDefault:false and stopPropagation:false, because the
installed manager otherwise consumes the event before calling the wrapper.
The wrapper returns immediately on composing Enter. For ordinary matching
events it calls preventDefault and stopPropagation, then the original callback
once, preserving the prior helper behavior. The engine's default requireReset
is false; do not change repeat/shortcut registration semantics.

In ChatInput put the predicate return before menu selection and ordinary send.
Replace its standalone Mod+Enter createHotkeysAttachment with submitOnModEnter
calling send('capture'); remove only the unused import/registration. Keep
existing ordinary Shift/Ctrl/Meta/Alt behavior and suggestion Tab/arrow behavior.

In AiPromptInput return on composing Enter before invoking the optional parent
keydown hook, so even a parent Enter submit cannot run prematurely. Other keys
and ordinary Enter still reach the parent first and respect defaultPrevented;
retain existing submit/stop, Shift newline, allowEmpty, disabled/status behavior.
Current production hosts ChatPanel and FloatingAssistant supply submit/stop,
not custom keydown; qualify a custom-parent fixture as an API counterfactual.

Map existing bare callers: DryRunPanel, CrmHygiene, ContactChat, PinboardOverlay
comment and add. Mod callers: TaskPromptDialog and PipelineSidebar. Retain exact
binding locations and their side-effect paths in the private caller ledger;
qualify actual attachment behavior and actual ContactChat optimistic transport,
plus rendered consumer seams without connecting live services.

### Phase 3 — D-02 cascade repair

In each component retain its existing scoped header rule for height:auto,
padding, text, layout and inner span. Move only `min-height:var(--control-height-xs)`
into a zero-specificity selector, for example
`:where(.ai-sources :global(.ai-sources-head))`. Apply the corresponding
ai-tool/ai-tool-head and ai-steps/ai-steps-head selectors.

A current Svelte compiler probe emits
`:where(.ai-sources.svelte-… .ai-sources-head)`, keeping specificity zero.
The unlayered shared app.css coarse/narrow selector then wins with its existing
active floor, while fine desktop keeps24/24/26. Do not duplicate a media query,
change token values, broaden data-dense or unconditionally apply the shell's
fine-density32px active-control minimum. Actual compiled/browser geometry is
the deciding evidence. Remove each resolved TODO only after its green proof.

### Phase 4 — D-03 assistant Escape ownership

Extend `runAssistantModalHotkey(event,isSuspended,action,assistantRoot = null)`
with an optional `HTMLElement | null` fourth argument. Preserve the fresh
isSuspended check first; it synchronously updates authority suspension and
reparenting before any event is consumed.

Only for Escape with a non-null root: read root.ownerDocument.activeElement.
If focus is outside root and its closest open native dialog is modal, return
without preventDefault or action. Use dialog.matches(':modal'); if that selector
is unsupported and throws, use the open-dialog ownership fallback. Do not
infer ownership from DOM order or merely from a modal being open. Focus in
root (including the surviving call pill) keeps assistant ownership.

After the gate, retain existing preventDefault/action behavior. Pass the root
state only from FloatingAssistant's Escape binding. Its Mod+J call remains the
same3-argument helper call; authority options/ownAssistantModalSurface observers,
popover fallback, reparenting and focus-session code remain otherwise unchanged.

### Phase 5 — D-04 quiet profile

Use a synthetic2,000-row actual DataTable in its own owned fixture, after heavy
local gates/reviewers finish. Record machine load, mounted row count, layout
events/main-task CPU attribution and first versus repeated far jumps. Use real
keyboard input, not production data. Keep raw traces and separate cold/warm
samples; do not call protocol/frame latency INP. If no reproducible root cause
is established, document no warranted product optimization. Any proven fix needs
the smallest explicit proposal/spec delta before editing virtualization.

### Phase 6 — Converge and qualify final heads

Run focused D1/D2/D3 proofs after each family, then the entire new strict matrix
and original87 matrix together on a clean committed candidate. Run i18n compile,
unit, architecture, full svelte-check/build/client-boundary canary, design/tokens,
static Storybook and a11y, format and all required meta gates sequentially.
Full checks may use task-local memory/CPU limits; never modify global tools or
weaken tests. Retain Node26 environment failure separately from Node22 passes.

Review Standards and Spec independently. Use validation-only no-mistakes with
--skip=push,pr,ci and official custody recovery; preserve every resulting repair
and requalify the final returned head. Do not use the meta wrong-main-base route.
Inspect actual policy bases/overlap and remote heads before publication; use
scoped pushes, explicit dev/master PR bases and real remote CI. Address review
asks/conflicts until ready for owner review. No new merge/deploy is performed.

## Complexity Tracking

No constitution exception is proposed beyond owner-required delayed draft-PR
creation. No shared package publish, persisted model or dependency is needed.

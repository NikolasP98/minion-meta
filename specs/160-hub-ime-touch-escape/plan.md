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
| Modify (comment only) | `src/lib/components/ui/foundations/Dialog.svelte` | Exact-site handoff ledger for independently reproduced pre-existing opener redirect; no runtime change. |
| Regenerate | `static/components.json` | Official `bun run components:manifest` projection of component source props and documentation; inspect the derived diff, with no test inventory or a11y baseline changes. |
| Modify | `.github/workflows/ci.yml` | Run the unchanged87 and new114 strict matrices sequentially in the existing three-engine critical-browser job; reuse its installed browser cache and retain synthetic evidence, with no new stack, timeout, retry or skip. |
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

Meta write allowlist (all paths repository-relative): modify
`specs/160-hub-ime-touch-escape/spec.md`, `plan.md`, `tasks.md`, `research.md`,
`data-model.md`, `quickstart.md`, `contracts/interaction.md`,
`contracts/required-scenarios.json`, and `checklists/requirements.md` beneath that
same feature directory; modify `specs/2026-12-06-hub-ime-touch-escape-spec.md`,
`specs/2026-12-06-hub-ime-touch-escape-spec.review.md`,
`proposals/2026-12-01-hub-modern-web-deeper.md`, create `proposals/2026-12-06-dialog-opener-redirect.md` solely as the handoff ledger;
create `proposals/2026-12-06-transcript-hybrid-pointer-space.md` solely for the
separately observed mixed-input qualification handoff;
and generated `specs/index.json`
and `proposals/index.json`. `.specify/feature.json` is ignored local selection,
not a tracked change and excluded from publication. Private evidence under
`.local/` is never published.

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

The exact38 case names are fixed in [contracts/required-scenarios.json](contracts/required-scenarios.json);
copy that list into the standalone Hub qualifier, with a source-contract comment.
Their Cartesian product with3 engines is the required114-pair set. Policy tests
and live negative CLI runs prove that subsets/missing engines cannot pass.
Preserve the failing pre-fix receipt and source patch; this red run must execute
the TO-BE assertions rather than simply label old observations a passing test.

Fixture construction is fixed as follows. All seven real helper binding sites
must demonstrate their positive ordinary input effect; an inert/unready caller
cannot pass. Use isolated page loads for each case/order, and reset only fixture
request/callback counters after mount readiness, never real component state to
hide a confirmation effect.

| Real consumer / case | Seed and input | Positive effect after ordinary key |
| --- | --- | --- |
| DryRunPanel / IME-caller-dry-run | Seed skillEditorState with one non-condition ChapterEntry: id fixture-chapter, name Synthetic chapter, empty description/guide/context/outputDef, positionX/Y0; chapterEdges=[] and chapterToolMap={}. Keep skill description empty so its onMount suggestion request exits normally. Fill actual #dry-run-prompt. | One intercepted `/api/builder/ai/dry-run` POST returning `{output:'Synthetic output',durationMs:1,usage:{promptTokens:1,completionTokens:1}}`, followed by one `/api/builder/ai/analyze-run` POST returning `{overallScore:100,dimensions:[],recommendations:[]}`; running/analyzing finish. Both confirmations produce neither request nor dryRun state. |
| CrmHygiene / IME-caller-hygiene | Render fixes=[], groups=[], blanks=[{id:'fixture-contact',name:null,messages:0}]. Native-click the section button named by m.crm_blanks_title() plus count1, exposed through fixture labels; do not assume it is the only .sec-toggle. Fill .brow input. | One intercepted `/api/crm/cleanup/standardize` POST, synthetic200 JSON{}, then .brow.done. Confirmation leaves the unfinished row and sends0 requests. |
| PinboardOverlay / IME-caller-pinboard-add | Assign typed workshopState.elements directly with one pinboard: instanceId fixture-board, type pinboard, position{x:0,y:0}, label Synthetic board, pinboardItems=[]. Set hostsState.activeHostId='fixture-host'; no real host/gateway connection. Pass elementId/onClose and fill its add input by localized placeholder. | Exactly one actual pin with typed text and cleared draft. Call existing flushDbSave() to flush the real local autosave; `workshop:autosave:fixture-host:elements` contains that one pin. Confirmation keeps elements/draft unchanged and no local-save/request effect. No active DB workspace is opened; the positive proof here is actual mutation+local autosave, not an invented PUT. |
| PinboardOverlay / IME-caller-pinboard-comment | Same typed board with one pin `{id:'fixture-pin',content:'Synthetic pin',pinnedBy:'user',pinnedAt:1,upvotes:[],downvotes:[],comments:[]}`. Native-click Add comment, fill its comment input. | Exactly one comment and cleared comment draft; flushDbSave persists that state locally. Confirmation preserves0 comments/no local autosave. Record all intercepted requests separately. |
| TaskPromptDialog / IME-caller-task-prompt | mode assign, agentName Synthetic agent, value bound to fixture state, onValueChange updates it; onSubmit increments a typed task-submit callback; onCancel closes fixture. Fill real textarea, then Ctrl+Enter. | Exactly one actual onSubmit invocation. The real Dialog keeps its existing dirty guard; this case does not use Escape to clean up, but closes its owned browser context. |
| PipelineSidebar / IME-caller-pipeline | groupMode none, sortMode order, viewContext simulate, hasSections false, selectedSectionId null, layerMeta/stepStatus{}, sections/classicSteps[], activeStep0, testing/loading false, disabledIds empty Set,totalCount0; bind testPrompt; non-run callbacks are inert fixture functions. Fill actual simulate textarea. | Ctrl+Enter invokes actual onRunTest exactly once. Both confirmation variants invoke it0 times with all readiness prerequisites satisfied. |
| ContactChat / IME-contact | Actual component rows=[], contactId fixture-contact, channel whatsapp; fill its real textarea. | Ordinary Enter creates one optimistic message and one intercepted contact message POST returning synthetic400 JSON `{error:'Synthetic fixture rejection'}`. Confirmations leave queue/draft unchanged and attempt0 POSTs. |

For generic helper cases, both synthetic confirmation orderings must leave the
parent bubble observer reachable and defaultPrevented false. Ordinary matching
Enter invokes one callback, forwards original event/context, prevents default
and stops propagation as before. Bare helper Shift/Ctrl/Meta/Alt variants do not
submit; Mod helper bare Enter remains a native textarea newline. Mac Mod uses
an explicitly emulated navigator.platform before module load; the Control helper
case explicitly emulates Linux platform and user agent so WebKit cannot silently
resolve Mod to Meta. Other caller inputs follow the engine's detected Mod; it is not Apple
hardware proof. Unattached native form: real Enter submits exactly once to a
fixture onsubmit handler that prevents navigation; no hotkey is attached there.

ChatInput's menu case seeds `gw.agents=[{id:'fixture-agent',name:'Synthetic agent'}]`
with userState.allowedAgentIds reading null from the existing synthetic page (getter; never assign it), while the synthetic page has no mapped org
list and conn.connected=false. Type `@Syn`, wait for its real suggestion list,
then confirm that both IME variants preserve draft/menu/reference count; real
Enter chooses the suggestion once. Plain ChatInput Enter submits once; guarded
Ctrl+Enter calls capture once, Shift+Enter remains newline, and current Alt+Enter
semantics remain unchanged. AiPromptInput parent case supplies an ordinary Enter
handler that records then preventDefaults, so its own submit stays0; composing
Enter must not invoke that parent submit hook. Streaming confirmation must not
call stop; ordinary Enter does once.

D3's ordinary Dialog/Sheet fixtures explicitly use guardDismiss=false and blank
fields. The separate dirty-guard compatibility case types text, observes the
discard prompt, chooses Keep editing and then closes its owned fixture context;
it never assumes dirty Escape closes the form. Authority dialogs use the actual
authority-change class. Each lifecycle case records modal count, active focus,
assistant panel/pill ownership and body overflow. Native focus-redirection uses
the real opener focus handler; no synthetic animationend or native close event
is dispatched. D2 fixture hosts use actual AppViewport, AiConversation/ChatBlocks
and the FloatingAssistant transcript, with synthetic messages and no real send.

For DISC-transcript, seed `ensureAgentChat('fixture-agent').messages` with an
assistant turn containing Anthropic thinking, tool_use id fixture-web/name
web_search/input{query:'synthetic'}, and text Synthetic answer. Add a user-role
tool_result block with tool_use_id fixture-web and content JSON containing
`[{url:'https://example.test/evidence',title:'Synthetic source'}]`. Keep conn
disconnected, no liveTools/stream/loading/sending. Render that same turn/results
through actual ChatBlocks inside AiConversation, then through the actual
FloatingAssistant (personal-agent fixture id matches). Native-open the AiSteps
header to reach its nested tool disclosure; require all three actual headers
to exist, toggle, retain aria-expanded, and honor the floor. No source URL is
followed and no chat callback is invoked. DISC-density-host switches actual
AppViewport compact/comfortable densities: fine1440 retains24/24/26 and narrow
or coarse remains44. DISC-no-detail renders AiToolCall with name and status success,
with no input/result/children (its default pending status would itself create detail): header
remains disabled/non-disclosing and aria-expanded absent.

Keep the coarse transcript setup in its declared pointer modality: opening
Steps and the assistant uses the same touch/native-pointer selection as the
disclosure controls. Immediate Space/Enter and every geometry/state/focus
assertion remain unchanged. The earlier unintended mouse-prelude plus touch
sequence has a preserved Chromium native-click loss observation and a separate
draft handoff; it is not claimed fixed by consistent coarse setup. A proposed
inactive-CSS wait was rejected by independent EGM review and is not applied.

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

Reuse unchanged `tests/fixtures/modern-web-five/App.svelte?mode=table`, rebuilt
from the candidate through its existing build.mjs into private output. It already
uses actual DataTable:2,000 rows id0–1999, name Synthetic record N, amount2000-N,
name/amount columns, stable row IDs, interactionMode grid, searchable, a650px
host and AppViewport density compact. Preserve the default full variant and
virtualization; do not substitute plain, fit height or a different overscan.

Create only the private driver
`.local/audits/2026-12-06-modern-web-deeper-build/profile-table.mjs` in the meta
workspace. Run it after heavy local gates/reviewers finish, using one owned
headless Chromium at1440x1000,dpr1,no-preference motion and the same pinned
executable used for qualification. Deny external transport. Record available
memory, CPU idle/load, source manifest and actual mounted [data-row-index] count;
do not force the historical42 count by changing layout.

Use5 fresh isolated browser contexts for cold samples. In each, navigate once
to ?mode=table, wait for fonts and first grid cell, native-click that cell and
assert logical row0. The first measured far jump is real Control+End, not bare
End (which changes the column only). Completion requires row1999 rendered and
the element named by the grid's aria-activedescendant having a closest
[data-row-index="1999"] row, followed by2 frames.
Then collect5 warm cycles in the same context. The unmeasured reset is real
Control+Home (header), then ArrowDown (first data row). Require its active
descendant to belong to [data-row-index="0"], require row0 mounted and await
2 frames before each timed Control+End, with no reload. Close the context
before the next cold sample. This gives5 cold and25 warm samples.

Around each measured jump collect Chromium CDP Tracing devtools.timeline,
v8 and blink.user_timing plus Profiler CPU sampling. Add performance marks
before the key and after the completion signal; save raw trace/CPU data and
separate input-to-frame elapsed time, largest RunTask/EventDispatch and Layout/
UpdateLayoutTree attribution within that span without double-counting nested
durations. Do not label protocol/frame latency INP or extrapolate field impact.
If CPU idle is below80% or available memory below4GiB, retain the load evidence
and defer a quiet claim rather than optimize a loaded-host sample. If no
reproducible root cause is established, document no warranted product change.
Any proven fix needs the smallest explicit proposal/spec delta before editing
virtualization; no optimization is pre-authorized by this profiling procedure.

### Phase 6 — Converge and qualify final heads

Run focused D1/D2/D3 proofs after each family, then the entire new strict matrix
and original87 matrix together on a clean committed candidate. Run i18n compile,
regenerate the component manifest after public API documentation changes,
unit, architecture, full svelte-check/build/client-boundary canary, design/tokens,
static Storybook and a11y, format and all required meta gates sequentially.
Full checks may use task-local memory/CPU limits; never modify global tools or
weaken tests. Retain Node26 environment failure separately from Node22 passes.

The existing critical-browser CI job already installs all three engines. Add
sequential policy/build/verify steps for each interaction fixture and an always
artifact upload for both synthetic evidence directories; retain the job's
existing40-minute budget and every existing critical-journey assertion.

Review Standards and Spec independently. Use validation-only no-mistakes with
--skip=push,pr,ci and official custody recovery; preserve every resulting repair
and requalify the final returned head. Do not use the meta wrong-main-base route.
Inspect actual policy bases/overlap and remote heads before publication; use
scoped pushes, explicit dev/master PR bases and real remote CI. Address review
asks/conflicts until ready for owner review. No new merge/deploy is performed.

## Complexity Tracking

No constitution exception is proposed beyond owner-required delayed draft-PR
creation. No shared package publish, persisted model or dependency is needed.

# Hub deeper interaction research — item 32

Source: Hub `f843322bb3bbab142c68b1260ee044a788e07fcc`, after five-fix browser proof
(87 scenarios, three engines). Research browser: Chromium 149.0.7827.55. All data,
callbacks and message requests are synthetic; the fetch stub intercepts requests
before any transport. No production database, messaging or business operation ran.

## D-01 — IME confirmation reaches three different submit boundaries

| Root boundary | Scenario / observed result | Caller map | Proposed scope |
|---|---|---|---|
| `src/lib/hotkeys/index.ts:65` | Composing Enter and Safari Enter/229 each invoke attachment callback | DryRunPanel → startDryRun; CrmHygiene → applyBlank; ContactChat → send → optimistic queue + message POST; PinboardOverlay → comment/add | Shared guard before invocation, preserving Shift/Mod+Enter and engine default-handling semantics |
| `src/lib/components/my-agent/ChatInput.svelte:289` | Both events invoke `onsubmit`; suggestion-selection Enter is also unguarded in source | Conversation/chat input → parent `onsubmit`; suggestion choice occurs before the send branch | Guard both menu selection and ordinary send; preserve mention, capture, running and owner-revision behavior |
| `src/lib/components/ai/AiPromptInput.svelte:108` | `isComposing` rejects ordinary event; Safari end-before-Enter/229 invokes `onsubmit` | FloatingAssistant and shared prompt consumers; optional parent `onkeydown` runs first | Consistent Safari fallback, without defeating parent key ownership or Stop/Send behavior |

Compatibility: pinned Google guidance recommends `isComposing || keyCode===229`
under the Enter gate. No new browser API is necessary. Native form implicit submit
is a different path; do not blanket-replace native semantics. Native OS IME and
Apple Safari were not exercised: these are synthetic event-order tests on actual
components. Fcitx5 is installed with keyboard-us active, but this headless workflow
has no native OS IME input path; no foreground browser/keyboard control was used.

Expected benefit: prevent premature send/selection. Measured benefit: none; research
reproduces the undesired callbacks and one fully intercepted synthetic POST per
ContactChat scenario. The five-fix palette guard remains deliberately local.

## D-02 — Assistant disclosures override the shared touch floor

| Component / root style | Coarse 320px | Coarse 390px | Caller |
|---|---:|---:|---|
| AiSources `.ai-sources :global(.ai-sources-head)` | 24px | 24px | ChatBlocks → AiSources |
| AiToolCall `.ai-tool :global(.ai-tool-head)` | 24px | 24px | ChatBlocks standalone/grouped tool rows |
| AiSteps `.ai-steps :global(.ai-steps-head)` | 26px | 26px | ChatBlocks reasoning/tool summary |
| Adjacent shared Button | 44px | 44px | Fixture reference control |

All three disclosures have no dense ancestor and expand on actual touch-emulated
taps. Their scoped `min-height: --control-height-xs` wins by specificity over
app.css's role-addressed coarse-pointer minimum. Preserve compact fine-pointer
rendering and the native Button/aria-expanded behavior; reconcile the scoped rule
with the shared floor. Do not change token values or classify this as a reproduced
tap-selection error. Expected benefit is easier touch interaction; no accuracy or
user-outcome improvement has been measured.

## D-03 — A background assistant consumes a focused ordinary dialog's Escape

Caller/lifetime map: FloatingAssistant global Escape → runAssistantModalHotkey →
authority-only suspension check → preventDefault → closeAssistant. Dialog's native
cancel path then does not run. `ownAssistantModalSurface` intentionally reparents the
assistant inside an ordinary open dialog and reserves special suspension for
authority-change dialogs; this behavior is not grounds to remove the top-layer
fallback or make the assistant modal.

Exact scenario: open the assistant; open a synthetic ordinary Dialog; focus
`#dialog-field`; press a real Escape. Before: modal=true, assistantPanel=true,
focus=dialog-field. After: modal=true, assistantPanel=false, focus=dialog-field.
The first Escape acts on the background panel instead of the focused modal.

Proposed scope: preserve authority ownership and Mod+J; let a focused ordinary
modal outside the assistant own Escape, while retaining the current page-level
assistant close path. Qualify both close orders, async reparenting and invoker
lifetimes. Expected benefit is correct dismissal ownership; no user outcome or
incident rate was measured. This is separate from MW-03 focus remount repair.

Checked-and-cleared candidate: DraggableWindow's close cleanup already limits
focus return to BODY or its own surviving surface, and its manual-popover fallback
exists because ordinary z-index cannot cross a native modal. Source inspection
alone does not certify every caller or justify deleting that fallback.

## D-04 — Bounded table rendering works; first far jump merits a quieter profile

Actual DataTable fixture: 2000 synthetic rows, 2 columns, 1440×1000 viewport. Real
Control+End/Home alternates the active descendant between row 1999 and the header;
42 body rows remain mounted in every sampled position. The stable virtualizer
instance, count synchronization and guarded item key are intentional lifetime
protections in DataTable's virtualizer block (around line 2190); overscan=24 has an
explicit measured-height/blank-band rationale. A smaller count is not evidence
that a replacement API would be faster.

The five protocol-plus-next-frame samples are 197.3, 30.2, 42.3, 45.7 and 49.6ms.
The trace records 2488 events and a longest renderer-main task of 131.327ms. The
first sample includes the first far virtualized jump. The machine was concurrently
running required checks; these numbers are diagnostic, not INP, a controlled
benchmark, or a speed-up claim. Source/caller map: grid key handler → cursorTo →
rowVirt.scrollToIndex → virtual window measurement/render → active descendant.

Proposed scope: repeat on a quiet machine with a warmed viewport and first-jump
case separated, then capture a CPU profile/layout attribution before changing
measurement or overscan. Expected benefit remains unquantified; measured benefit
is absent because no optimization was implemented. Preserve current bounded DOM
and keyboard semantics while establishing any performance budget.

## Evidence and limits

Workspace evidence: `.local/audits/2026-12-01-modern-web/deeper/evidence/results.json`,
`ime-touch-results.json`, real screenshots and `table-interactions.trace.json`.
The local fixture/build/verifier are retained beside them. The visual review is
`.local/audits/2026-12-01-modern-web/report.html`.

This second pass covers four bounded areas, not all Hub routes or the remaining
guidance corpus. D-01–03 are recommendations with source TODO/proposal tracking;
no broader behavior was changed. There is no production, OS IME, real touch-device,
screen-reader speech or cross-engine research certification beyond the separately
qualified five corrections.

## Qualification diagnostic — observer notification attribution

The final full Storybook accessibility run at Hub
`e85d45fb293b2ca19814caf7ce078121ca8444e4` logs ResizeObserver delivery notifications
while passing all 1,227 stories with overall Vitest success and no unmeasured story.
A task-local Vite loader then replaces only WeekStrip with its pinned `d1c7b065`
source, keeping the same real module ID, caller and test configuration. Baseline
and fixed BookingCalendar variants each pass 23/23 stories and log three notifications.
The comparison clears a new WeekStrip regression as the explanation; it does not
certify the underlying observers or all their callers as safe.

Source map for further attribution, if warranted: BookingCalendar's viewport-height,
horizontal-runway width and month-row measurement observers (around lines 756, 892 and 956).
Do not change their scheduling or suppress the notification based on console text
alone. Evidence is `implementation/resize-observer-comparison.json` and the paired
logs/results under the preserved audit directory. No optimization or broader fix
was made for this diagnostic.

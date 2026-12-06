# Feature Specification: Hub IME, touch and focused Escape

**Feature Branch**: meta `fix/hub-ime-touch-escape`; Hub `fix/ime-touch-escape`
**Created**: 2026-12-06 UTC
**Status**: Approved for implementation; fresh baseline and two independent review passes complete
**Input**: Owner: “merge both if green and check production. Then start fixing the deeper findings.” Item70 authorizes D-01/D-02/D-03 and quiet D-04 investigation. New deeper PRs may open after validation; new merges are not authorized.

## User Scenarios & Testing

### User Story 1 — Confirm composed text without sending it (Priority: P1)

A person confirms an IME candidate in a chat or attached text field. That Enter
finishes composition without submitting, choosing a suggestion, capturing a task,
stopping a reply or enqueuing/POSTing a message. Ordinary Enter and each surface's
existing modifier semantics remain intact.

**Independent Test**: Actual consumers with synthetic transport replay composing
Enter/keyCode13 and compositionend-before-Enter/keyCode229, then ordinary trusted
keys. Confirmation produces zero semantic effects; ordinary input produces the
expected single callback, newline or native implicit form submission.

**Acceptance Scenarios**:

1. Both shared submission attachments reject confirmation before their callback
   or the hotkey engine's default/propagation cancellation.
2. ChatInput rejects confirmation with suggestions open or closed, including its
   separate Mod+Enter capture attachment.
3. AiPromptInput rejects confirmation in idle and streaming states. Ordinary
   caller keydown ownership and `defaultPrevented` remain intact.
4. Bare Enter, Shift+Enter and Mod+Enter retain each current surface's meaning;
   unattached native forms retain native implicit submission.

### User Story 2 — Operate disclosures with a coarse pointer (Priority: P2)

A person expands sources, a tool call or working steps on a narrow touch viewport.
Targets honor the shared 44px floor; fine-pointer transcripts retain compact density.

**Independent Test**: Actual AiSources/AiToolCall/AiSteps at 320/390 CSS pixels and
desktop, coarse/fine input, native pointer and Enter/Space, and aria-expanded.

**Acceptance Scenarios**:

1. All three interactive targets without dense ancestors measure at least 44px
   at 320/390 coarse widths, with reachable expanded content and bounded overflow.
2. Fine-pointer desktop targets retain their fresh measured compact baseline;
   keyboard and pointer each toggle once, preserving labels/disclosure state.
3. Tool calls without detail do not gain a misleading disclosure or aria-expanded.
   ChatBlocks/AiConversation/FloatingAssistant and transcript replay remain intact.

### User Story 3 — Dismiss the focused ordinary modal first (Priority: P1)

With a background nonmodal assistant open, a person opens an ordinary native Dialog
and focuses its field outside the assistant panel. One Escape dismisses the modal
and leaves the assistant open; later page-owned Escape may minimize the assistant.

**Independent Test**: Actual FloatingAssistant/native Dialog, both close orders,
authority dialogs, native callback focus routing and top-layer fallback.

**Acceptance Scenarios**:

1. Focused ordinary modal Escape reaches native dismissal without assistant cancellation.
2. Assistant-panel/page focus keeps existing Escape behavior and focus return.
   Mod+J remains unchanged; the new ownership rule applies only to Escape.
3. Authority dialogs still suspend/hide/inert the assistant immediately, including
   before reactive options/observer delivery. Reparenting/popover fallback, native
   callback focus, active-call ownership and scroll locks remain intact.

### Edge Cases

- Safari may report compositionend before Enter with isComposing false and keyCode229.
- A separate element-level Mod+Enter attachment can act before the delegated
  textarea handler; this is listener ordering, not a capture-phase registration.
- Parent keydown ownership, repeated keys, modifiers, suggestion selection and
  active-reply stop callbacks must not produce premature or duplicate effects.
- The assistant may be reparented into a modal while focus is outside its panel.
- The modal or assistant can close first; a surviving callback may redirect focus.

## Requirements

### AS-IS and evidence

Baseline Hub master is `e5cef83cf3732357b18dff6f715b58f8b2a18094`, after the
original five-fix release and region/default-kind successors. All 29 qualified
feature hashes remain unchanged, with no shared widget/archive/token overlap.

- `minion_hub/src/lib/hotkeys/index.ts:65` forwards bare Enter directly; its Mod
  helper also forwards directly. Installed TanStack `hotkey-manager.ts:522`
  consumes a match before invoking its callback, so callback-only early return
  cannot undo earlier default handling.
- `minion_hub/src/lib/components/my-agent/ChatInput.svelte:289` handles suggestion
  Enter and send without an IME guard; a separate Mod+Enter attachment captures.
- `minion_hub/src/lib/components/ai/AiPromptInput.svelte:108` checks isComposing
  after a caller handler and does not reject keyCode229.
- The three AI disclosures still set scoped min-height to the 24px extra-small
  token. Fresh current-component measurements are 24/24/26px at 320/390, against
  a 44px adjacent shared Button; desktop fine-pointer baseline is also 24/24/26px.
- `FloatingAssistant.svelte:152` routes Escape through `runAssistantModalHotkey`,
  guarding authority suspension without focused ordinary-modal ownership. The
  fresh native-browser case closes the assistant first and leaves the modal open.

All three families reproduced on the current source in Chromium158.0.8127.18,
Firefox159.0 and WebKit27.2. ContactChat attempted one intercepted POST for each
synthetic confirmation ordering in every engine. Firefox has no touch-emulation
support here; its native pointer at narrow widths tests the same shared narrow
floor, and is not described as coarse input. Baseline receipts and screenshots
are private workspace audit evidence; no production transport or voice operation
was invoked. This baseline observes existing defects; the TO-BE regression suite
must still demonstrate a fresh failing run before product code is changed.

### Functional Requirements / TO-BE

- **FR-001**: Shared Enter submission attachments and both composer boundaries
  reject composing Enter and keyCode229 before semantic effects or early default
  handling. Unfinished text must not submit, select, capture, stop, enqueue or POST.
- **FR-002**: Map and qualify every current bare/Mod helper caller, including
  ContactChat's optimistic queue and intercepted message transport.
- **FR-003**: Preserve ordinary Enter/modifier behavior, parent ordinary-key
  ownership and native form semantics; do not blanket-intercept native controls.
- **FR-004**: Reconcile only the three private disclosure minima with the shared
  coarse/narrow floor, preserving compact fine-pointer geometry and disclosure
  semantics. No new dense exception, token value or primitive fork.
- **FR-005**: Gate only assistant Escape by focused modal/panel ownership; preserve
  authority suspension, both close orders, native callbacks, Mod+J and fallback.
- **FR-006**: Actual-component regressions include Chromium/Firefox/WebKit and reject
  missing engines. Synthetic IME/calls, emulated touch and hardware proof stay distinct.
- **FR-007**: Requalify the original strict 87-pair matrix after hotkey/assistant
  edits. Full unit/type/build, architecture, governance, Storybook/a11y, separate
  standards/spec review, independent review and exact-head CI remain gates.
- **FR-008**: Profile D-04 quietly with 2,000 rows: first/warm jumps, mounted counts,
  main-task/layout attribution. Do not optimize or replace virtualization/overscan
  unless a root cause is measured and the smallest scoped follow-up is warranted.

### DELTA and proving tests

| Finding | Narrow transition | Executable evidence |
| --- | --- | --- |
| D-01 | Guard shared attachments and local Enter before their semantic effects. | Fresh red/green callbacks, default/propagation, intercepted queue/transport; ordinary/modifier/native-form input. |
| D-02 | Reconcile three private minima with the shared floor. | Fresh coarse/fine geometry, actual pointer/Enter/Space, aria-expanded and host/replay checks. |
| D-03 | Gate only assistant Escape by focused modal/panel ownership. | Fresh red/green ordinary/authority modal, immediate/fallback cases, both orders, focus/scroll locks. |
| D-04 | Measure first versus warm far jumps before any optimization. | Quiet trace/CPU/layout attribution; no product change is a valid result. |

### Key Entities

No persisted entity, schema, API, route, navigation item or user-facing string is
added. Event ownership and temporary test counters are local state.

## Success Criteria

### Measurable Outcomes

- **SC-001**: Both synthetic confirmation orderings produce zero premature semantic
  or business-request effects, followed by the expected ordinary-key effect.
- **SC-002**: All three targets reach 44px at both narrow coarse widths without
  growth of the fresh fine-pointer compact baseline.
- **SC-003**: One trusted Escape closes the focused ordinary modal while the
  assistant survives; expected focus/locks hold across both close orders.
- **SC-004**: Full three-engine matrices qualify with no weakened assertion,
  timeout, retry, skip, rule or baseline.
- **SC-005**: Deeper PRs have final-head qualification, green CI, handled conflicts
  and addressed review findings before owner review; no new merge is performed.

## Assumptions

- Explicit owner build authorization settles D-01/D-02/D-03 scope. EGM reviewers
  run sequentially, fresh-context, with explicit files and at most two rounds.
  Reports remain private; host instruction-file exclusion is unverified.
- Coordinator instruction `msg_f163b3332a15` allows deeper work while cumulative
  release QA remains open. Cancellation is never relabeled success. Report a
  real affected CI failure/production regression before proceeding.
- Local gates use installed Node22 matching CI's major, after the preserved
  Node26 HappyDOM incompatibility; no global tool/config upgrade.
- D-04 and release route-state delay carry no speculative optimization or
  invented performance benefit.

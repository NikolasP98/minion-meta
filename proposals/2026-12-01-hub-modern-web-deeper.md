---
id: 2026-12-01-hub-modern-web-deeper
title: Research follow-up — composition ownership, assistant Escape and touch disclosures
status: approved
created: 2026-12-01
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, test]
source: hub-modern-web-audit-item-32
---

# Deeper Hub interaction findings

## Authorized implementation continuation — December 6 UTC

The owner's later instruction, “merge both if green and check production. Then
start fixing the deeper findings,” authorizes building D-01, D-02 and D-03 under
item70, plus quiet D-04 investigation. The original five-fix PRs have merged and
the coordinator accepted the observed production behavior prerequisite while
keeping cumulative cancelled QA open on item69. The research-only boundaries
below describe the original investigation; this continuation is specified in
[Spec Kit 160](../specs/160-hub-ime-touch-escape/spec.md). New deeper PRs may open
after validation, but their merges and production mutations are not authorized.

Owner: "Keep looking for deeper opportunities". This is item 32, separate from the
five authorized corrections in item 31. It authorizes research and recommendations,
not these broader product changes.

## AS-IS

Synthetic actual-component evidence at Hub `f843322bb3bbab142c68b1260ee044a788e07fcc`
confirms three additional defect families:

1. **D-01, composition ownership.** The shared `submitOnEnter` attachment invokes its
   callback for both `isComposing=true` and Safari's Enter/229 ordering. ContactChat
   attempts a message POST (intercepted entirely in the fixture) in both cases.
   `my-agent/ChatInput` also invokes its callback in both cases. `AiPromptInput` rejects
   the ordinary composing event but invokes its callback for the Safari ordering.
2. **D-02, touch disclosure sizing.** AiSources and AiToolCall are 24px high;
   AiSteps is 26px, at both 320px and 390px under a coarse pointer, with no `data-dense`
   ancestor. The adjacent shared Button is 44px. Scoped forwarded-class minima win
   over the global touch floor. Actual taps still expand all three; this is a Hub
   ergonomics-contract gap, not a claimed WCAG 24px target-size failure.
3. **D-03, Escape ownership.** With the nonmodal assistant open, open an ordinary
   native Dialog and focus its input. The first Escape minimizes the assistant and
   leaves the focused native modal open; a second Escape is required. The global
   assistant handler prevents native dismissal whenever assistant.open, regardless
   of whether the ordinary dialog owns focus. Authority dialogs already suspend it.

Details, caller map, scenarios and measured limits are in
[`audits/2026-12-01-hub-modern-web-deeper/report.md`](../audits/2026-12-01-hub-modern-web-deeper/report.md).
The source TODO(handoff) comments at each root point to this proposal.

## TO-BE

Composing text never triggers an unfinished command or send; shared and local Enter
boundaries use a consistent guard, while explicit submit buttons and Mod+Enter retain
their semantics. Assistant disclosures honor the shared coarse-pointer floor while
remaining compact for fine pointers. Escape belongs to the focused ordinary modal
when focus is outside the assistant; page-level assistant dismissal and authority
ownership remain intentional and tested.

## DELTA / proposed scope

- D-01: Centralize an IME-confirmation predicate and apply it to the attachment,
  ChatInput's suggestion/send branches and AiPromptInput. Qualify all attachment
  callers: DryRunPanel, CrmHygiene, ContactChat and PinboardOverlay; do not assume a
  shared callback guard alone prevents a hotkey engine's earlier default handling.
- D-02: Reconcile three scoped disclosure minima with the shared touch floor;
  qualify ChatBlocks/AiConversation/FloatingAssistant and transcript replay at both
  pointer types. No shared token value or dense-table policy change.
- D-03: Qualify focused modal/assistant ownership before the assistant consumes
  Escape. Keep Mod+J and ordinary-page Escape behavior, and preserve authority-dialog
  suspension. Prove modal→assistant reparenting and focus across both close orders.
- D-04: Investigate the first virtual-table jump only after a quieter repeat/profile.
  One 2000-row synthetic trace contains a 131.327ms renderer task on the first far
  jump; later protocol-plus-frame samples are 30.2–49.6ms. These are not INP or field
  metrics, and no optimization benefit has been measured. Do not tune overscan or
  replace the virtualizer based on this one loaded-machine sample.

## Out of scope

No implementation of these broader changes, production database access, production
messages or records, workshop opening, merge/deploy, dependency removal or blanket
native-API adoption. The previously reported replaceChildren, scrollbar styling and
browser-policy opportunities are not repeated here.

## Verification / definition of done for a future implementation

Re-run the preserved synthetic consumer fixture and all corresponding production
caller regressions, with pinned composition/Safari ordering and real normal keys;
qualify coarse/fine touch dimensions, modal focus/escape ownership and lifecycle
boundaries across available engines. Native OS IME and device proof remain separate.
For performance, retain traces and comparable runs and state measured benefit
separately from expected benefit before changing product code.

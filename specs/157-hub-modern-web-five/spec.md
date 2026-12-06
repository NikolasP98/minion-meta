# Feature Specification: Five Hub interaction corrections

**Feature Branch**: `fix/hub-modern-web-five` (meta), `fix/modern-web-five` (Hub)
**Created**: 2026-12-01
**Status**: Approved for implementation by owner request
**Input**: "fix all five and validate them before opening a PR. Keep looking for deeper opportunities".

## User Scenarios & Testing

### US1 — Select a date on a phone (P1, MW-01)

AS-IS: WeekStrip's seven shrinking grid tracks fit between two 44px navigation
buttons, but shared Button minimum widths exceed those tracks. Adjacent rectangles
overlap by 14px at 320px and 4px at 390px in the preserved audit.
TO-BE: Every visible day has an independent target at least 44px on coarse pointers.
Week navigation remains reachable; keyboard date choice and landscape navigation work.
DELTA: Let the day region scroll within its bounds while navigation stays outside it;
do not reduce shared target sizes or hide the strip on landscape phones.
Acceptance: At desktop, 320px, 390px and landscape, actual pointer/touch clicks near
both edges of adjacent visible targets choose their date. Tab/Enter reaches days and
both week arrows. No document overflow. The selected date remains visible.

### US2 — Dismiss native overlays reliably (P1, MW-04)

AS-IS: Dialog waits only for animationend; a no-preference→reduce change followed
immediately by Escape can leave `dialog:modal` invisible and body scrolling locked.
TO-BE: Every close completes even when an animation finishes, cancels, becomes zero
duration or disappears. Reopening invalidates completion from the previous close.
DELTA: Observe the browser's actual exit-animation completion/cancellation, with
immediate completion when none exists. Preserve dirty guards and native focus return.
Acceptance: Modal and Sheet both pass normal animation, static reduce, immediate live
reduce+Escape, 500ms delayed Escape, zero duration, real animation.cancel(), rapid
close/reopen, nested dropdown Escape and concurrent scroll-lock-owner cases. Native
modal state clears, focus returns to the connected opener, and only this owner's
scroll lock is released. Real lifecycle proof cannot consist solely of fired events.

### US3 — Open and leave the nonmodal assistant with a keyboard (P1, MW-03)

AS-IS: Opening removes the focused launcher; closing remounts it without returning
focus, leaving BODY focused. Mod+J has a separate composer-focus attempt.
TO-BE: Visible-launcher Enter focuses a useful enabled control; Escape/minimize restores
the remounted launcher or connected invoking control when the panel still owns focus.
DELTA: Track opening/closing focus across remounts without a focus trap or modal conversion.
Acceptance: Real keyboard launcher/Mod+J open-close, pointer opening, minimize,
connected/offline states, authority-dialog suspension and immediate hotkey ownership
pass. Tab can reach the page; an intentional focus change outside is never stolen.

### US4 — Confirm composed search text safely (P1, MW-02)

AS-IS: CommandPalette's Enter hotkey executes during composition.
TO-BE: `isComposing` or Safari's Enter `keyCode===229` confirmation does not execute,
navigate or close. A subsequent ordinary Enter works. Arrow keys and Escape work.
DELTA: Guard the palette action at its event boundary, using the keyCode fallback
documented in pinned Google guidance; avoid widening shared hotkeys without evidence.
Acceptance: Synthetic compositionstart/Enter/compositionend and Safari ordering
(compositionend before Enter/229) through the mounted handler preserve the panel and
navigation count. Ordinary real Enter then executes once. Attempt native OS IME only
if available and label synthetic evidence honestly.

### US5 — Enter a customer's birth date on a phone (P2, MW-05)

AS-IS: CustomerQuickAdd's scoped minimum height overrides the shared coarse-pointer
floor: native birth-date input is 28px while neighboring inputs are 44px.
TO-BE: Native date semantics, label and validation remain; coarse pointer/narrow
controls are at least 44px, while fine desktop density stays compact.
DELTA: Adopt the shared active minimum in this scoped rule, with its compact fallback.
Acceptance: 320/390px date and adjacent fields fit with no horizontal overflow;
date semantics and label remain, invalid required fields still fail validation,
and fine desktop date height stays 28px. No customer creation is sent.

## Requirements and success criteria

FR-01–05: Each story above is independently testable and must pass before PR creation.
FR-06: Qualify all five on one built actual-component fixture using real keys and
pointer events; use Chromium and available Firefox/WebKit and disclose missing engines.
FR-07: Keep baseline failure and fixed evidence tied to exact source commits.
FR-08: Required checks must pass on the final candidate; no source-grep test proxies.
FR-09: Preserve unrelated work, existing tokens, auth boundaries and intentional fallbacks.
SC-01: All five corrected interactions pass their acceptance matrix, with zero document
overflow in specified widths and no retained native modal after settled dismissal.
SC-02: No PR exists until pre-PR validation is recorded on item 31; meta PR precedes Hub PR.

## Edge cases and assumptions

The owner has authorized only the five corrections. Deeper research (item 32) follows
their validation and may propose broader fixes; it cannot silently expand this patch.
Browser fixtures use synthetic data and deny real network access. OS IME, touch hardware
and Safari on an Apple device are distinct from synthetic cross-engine event proof.
Shared-dialog consumers must be qualified together, as recorded in the a11y S3 context.

## Out of scope

No merge or deployment; production DB access including reads; production record/settings
writes; assistant messages; workshop opening; unrelated product changes; broad native-API
adoption; the already reported replaceChildren/scrollbar/browser-policy opportunities.

---
id: 2026-12-06-dialog-opener-redirect
title: Keep an ordinary Dialog opener focus redirect after native close
status: approved
created: 2026-12-06
updated: 2026-12-06
repos: [minion_hub]
tags: [ui, test]
source: spec-160-execution
---

# Ordinary Dialog opener redirect

AS-IS: an isolated Chromium component probe opened a blank ordinary Dialog with
no assistant panel open, attached a one-shot focus handler to its opener that
focuses another control, and dismissed with trusted Escape. Focus events reached
the redirect target and then the opener; final focus was the opener. Dialog's
`releaseModalState()` queues opener.focus() before native close also restores it.
Its runtime source is unchanged from the released baseline; this is independent
of Spec160's assistant Escape ownership correction. Private probe evidence stays
in the worker audit directory and is not published with this proposal.

TO-BE: an opener's synchronous focus handler may choose another surviving control
without a second automatic restoration overwriting that choice. Native dismissal,
scroll locks, ordinary focus return and dirty guards remain intact.

DELTA: a future narrow spec must pin native versus queued restoration ordering,
reproduce one-shot redirects red in available engines, and choose the smallest
correction preserving normal return, opener removal/disablement and reopen races.
The exact-site TODO is in `src/lib/components/ui/foundations/Dialog.svelte` at
releaseModalState. No runtime correction is included in Spec160.

This is a draft follow-up, not an expansion of the owner's three-family build
or an authorized merge. Out of scope: redesigning Dialog, changing assistant
focus ownership, or claiming a production regression from synthetic evidence.

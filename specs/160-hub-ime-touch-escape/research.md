# Research decisions

- Current three-engine baseline confirms D-01/D-02/D-03 on post-release master;
  this is source/runtime evidence, not an inference from secondary literature.
- TanStack's installed manager consumes matches before callbacks. Guarded
  submission attachments must opt out of that early consumption and restore it
  only after the ordinary-event decision. Default requireReset is false.
- A shared pure Enter predicate covers composing=true and Safari229 ordering.
  Native forms and unrelated global shortcuts are not intercepted.
- Current AiPromptInput hosts do not provide custom keydown, but its public
  ordinary parent-hook/defaultPrevented contract remains tested.
- A compiler-only temporary probe confirmed a whole :where selector retains
  zero specificity after Svelte scoping. Moving only the private min-height
  lets the existing shared coarse/narrow floor win without growing fine density.
- Assistant authority suspension must run before the ordinary-focus gate.
  Passing the root only at Escape preserves Mod+J and existing native focus logic.
- D-04 remains measured investigation; no virtualizer replacement is proposed.
- Firefox touch emulation is unavailable. Native pointer/narrow-floor checks
  remain Firefox engine evidence, never a claim of physical/coarse Firefox input.

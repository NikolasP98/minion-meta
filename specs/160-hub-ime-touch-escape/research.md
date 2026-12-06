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

## Quiet table profile disposition

The refreshed DataTable source includes upstream9f74c76a width correction. An
unchanged2,000-row fixture collected5 first and25 warm far jumps after native
Control+Home→ArrowDown resets. Preflight CPU idle96.1%, available memory8.3GiB.
Largest renderer main task: first24.554ms, warm18.901ms; median layout interval
union4.097/4.377ms. Far-end mounted count40, recorded rather than forced to the
historical42. The historical131ms loaded-host task did not reproduce. No proven
pathological root cause warrants a virtualization product change. Input-to-frame
protocol timings include trace/sampling overhead and are not INP or field impact.
Private raw traces/CPU profiles retain the measurement and source identity.

# Interaction contracts

- `isComposingEnter(KeyboardEvent): boolean` is pure and Enter-specific.
- `submitOnEnter(HotkeyCallback)` and `submitOnModEnter(HotkeyCallback)` preserve
  their existing attachment API and callback context; composing Enter has no
  submission/default/propagation effect from these helpers.
- AiPromptInput custom ordinary keydown remains first and can prevent default;
  composing Enter is rejected before submission-related parent hooks.
- Disclosure public props, labels and aria-expanded are unchanged; the shared
  coarse/narrow floor overrides only compact private minimum-height defaults.
- `runAssistantModalHotkey` gains an optional root argument. Only Escape with
  focused native modal content outside that root yields to native dismissal;
  authority suspension and three-argument Mod+J behavior remain unchanged.

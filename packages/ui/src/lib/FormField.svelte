<script lang="ts" module>
  import type { Snippet } from 'svelte';

  /** Every way a text field can be named. All optional here; `FieldName` requires one. */
  interface FieldNameKeys {
    /** Visible label above the control. */
    label?: string;
    /** Id of a visible label elsewhere on screen (for example a column header). */
    labelledBy?: string;
    /** Name for assistive technology when nothing on screen names the field. */
    ariaLabel?: string;
    /** Native spelling of `labelledBy`, for callers that hand out ARIA attributes (a form-field wrapper). */
    'aria-labelledby'?: string;
    /** Native spelling of `ariaLabel`. */
    'aria-label'?: string;
  }

  /** A text field always has an accessible name: its own visible `label`, the id of a visible
   *  label elsewhere on screen (`labelledBy` / `aria-labelledby`), or, with no visible label,
   *  `ariaLabel` / `aria-label`. A native spelling wins over its camelCase twin. */
  export type FieldName = FieldNameKeys &
    (
      | { label: string }
      | { labelledBy: string }
      | { ariaLabel: string }
      | { 'aria-labelledby': string }
      | { 'aria-label': string }
    );

  export interface FormFieldControl {
    id: string;
    describedBy?: string;
    invalid: boolean;
    required: boolean;
    disabled: boolean;
  }

  export interface FormFieldProps {
    id?: string;
    label: string;
    helper?: string;
    error?: string;
    required?: boolean;
    disabled?: boolean;
    class?: string;
    children: Snippet<[FormFieldControl]>;
  }
</script>

<script lang="ts">
  const generatedId = $props.id();
  let {
    id,
    label,
    helper,
    error,
    required = false,
    disabled = false,
    class: cls = '',
    children,
  }: FormFieldProps = $props();

  const controlId = $derived(id ?? `field-${generatedId}`);
  const describedBy = $derived(
    [helper ? `${controlId}-helper` : undefined, error ? `${controlId}-error` : undefined].filter(Boolean).join(' ') || undefined,
  );
  const control = $derived<FormFieldControl>({
    id: controlId,
    describedBy,
    invalid: Boolean(error),
    required,
    disabled,
  });
</script>

<div class={`flex flex-col gap-[var(--space-field-gap)] ${cls}`} data-part="field">
  {#if label}
    <label
      for={controlId}
      class="text-[length:var(--font-size-label)] leading-[var(--line-height-compact)] font-[var(--font-weight-medium)] text-[var(--color-text-secondary)]"
      data-part="field-label"
    >
      {label}
      {#if required}
        <span class="text-[var(--color-danger-fg)]" aria-hidden="true">*</span>
        <span class="sr-only"> required</span>
      {/if}
    </label>
  {/if}

  {@render children(control)}

  {#if error}
    <span
      id={`${controlId}-error`}
      class="text-[length:var(--font-size-caption)] leading-[var(--line-height-compact)] text-[var(--color-danger-fg)]"
      role="alert"
      data-part="field-error"
    >{error}</span>
  {/if}
  {#if helper}
    <span
      id={`${controlId}-helper`}
      class="text-[length:var(--font-size-caption)] leading-[var(--line-height-compact)] text-[var(--color-text-tertiary)]"
      data-part="field-helper"
    >{helper}</span>
  {/if}
</div>

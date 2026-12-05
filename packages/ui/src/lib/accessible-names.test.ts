/**
 * Input, Textarea and Select always have an accessible name (hub components AI-ready, S4b).
 * The `satisfies` lines are checked by `pnpm typecheck` (svelte-check): if the name ever becomes
 * optional again, an `@ts-expect-error` line stops erroring and the check fails. The tests below
 * check that each way of naming reaches the native control.
 */
import { describe, expect, it } from 'vitest';
import { render } from 'svelte/server';
import type { ComponentProps } from 'svelte';
import Input from './Input.svelte';
import Select from './Select.svelte';
import Textarea from './Textarea.svelte';

type InputProps = ComponentProps<typeof Input>;
const input = { value: '', type: 'email' as const };
({ ...input, label: 'Email' }) satisfies InputProps;
({ ...input, labelledBy: 'email-heading' }) satisfies InputProps;
({ ...input, ariaLabel: 'Email' }) satisfies InputProps;
({ ...input, 'aria-labelledby': 'email-heading' }) satisfies InputProps;
({ ...input, 'aria-label': 'Email' }) satisfies InputProps;
// @ts-expect-error an input with no name
input satisfies InputProps;

type TextareaProps = ComponentProps<typeof Textarea>;
const textarea = { value: '', rows: 3 };
({ ...textarea, label: 'Notes' }) satisfies TextareaProps;
({ ...textarea, labelledBy: 'notes-heading' }) satisfies TextareaProps;
({ ...textarea, ariaLabel: 'Notes' }) satisfies TextareaProps;
({ ...textarea, 'aria-labelledby': 'notes-heading' }) satisfies TextareaProps;
({ ...textarea, 'aria-label': 'Notes' }) satisfies TextareaProps;
// @ts-expect-error a textarea with no name
textarea satisfies TextareaProps;

type SelectProps = ComponentProps<typeof Select>;
const select = { value: 'main', options: [{ value: 'main', label: 'Main' }] };
({ ...select, label: 'Clinic' }) satisfies SelectProps;
({ ...select, labelledBy: 'clinic-heading' }) satisfies SelectProps;
({ ...select, ariaLabel: 'Clinic' }) satisfies SelectProps;
({ ...select, 'aria-labelledby': 'clinic-heading' }) satisfies SelectProps;
({ ...select, 'aria-label': 'Clinic' }) satisfies SelectProps;
// @ts-expect-error a select with no name
select satisfies SelectProps;

const controls = [
  ['Input', Input, 'input'],
  ['Textarea', Textarea, 'textarea'],
  ['Select', Select, 'select'],
] as const;

describe.each(controls)('%s accessible name', (_name, Component, tag) => {
  const control = (props: Record<string, unknown>) => {
    // The union is proven above; the loop only needs one props shape for all three.
    const { body } = render(Component as typeof Input, { props: props as InputProps });
    return { body, element: body.match(new RegExp(`<${tag}\\b[^>]*>`))?.[0] ?? '' };
  };

  it('names the control by its visible label', () => {
    const { body, element } = control({ label: 'Clinic' });
    const id = element.match(/\sid="([^"]+)"/)?.[1];
    expect(id).toBeTruthy();
    expect(body).toContain(`for="${id}"`);
    expect(element).not.toContain('aria-label=');
  });

  it('points at a label elsewhere on screen', () => {
    const { body, element } = control({ labelledBy: 'clinic-heading' });
    expect(element).toContain('aria-labelledby="clinic-heading"');
    expect(body).not.toContain('<label');
  });

  it('takes a non-visible name when nothing on screen names it', () => {
    const { body, element } = control({ ariaLabel: 'Clinic' });
    expect(element).toContain('aria-label="Clinic"');
    expect(body).not.toContain('<label');
  });

  it('takes the native spellings, which win over the camelCase ones', () => {
    const { element } = control({ 'aria-labelledby': 'clinic-heading', labelledBy: 'other' });
    expect(element).toContain('aria-labelledby="clinic-heading"');
    expect(element).not.toContain('other');
    expect(control({ 'aria-label': 'Clinic' }).element).toContain('aria-label="Clinic"');
  });
});

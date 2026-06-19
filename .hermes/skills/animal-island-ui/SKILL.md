---
name: animal-island-ui
description: Build and edit React or TypeScript UIs with the `animal-island-ui` component library. Use when Codex needs to generate, review, or fix code that imports from `animal-island-ui`, choose legal props and enum values for its exported components, add the required package style import, or avoid unsupported variants, deep imports, and made-up styling props.
---

# Animal Island UI

Read [references/AI_USAGE.md](references/AI_USAGE.md) first. Treat it as the canonical source for imports, prop names, defaults, required fields, recipes, and hard rules. Prefer it over memory and do not invent API surface area.

## Workflow

1. Identify the task and jump to the matching section in [references/AI_USAGE.md](references/AI_USAGE.md).
2. Use `## 0. Setup` and `## 5. Minimal boilerplate` for app entry wiring and first-use setup.
3. Use the relevant `### 1.x` component section for prop names, defaults, required fields, and enum values.
4. Use `## 2. Common Recipes` when the user asks for a pattern such as a form row, confirm dialog, FAQ page, or intro modal.
5. Re-check `## 3. HARD RULES for AI code generation` before finalizing code.

## Implementation Rules

- Import components and types only from the package root: `animal-island-ui`.
- Import `animal-island-ui/style` once at the app entry before any component usage.
- Use only props and legal values documented in the reference.
- If the user wants customization that is not exposed as a prop, wrap the component or style via `className` and CSS instead of inventing new props.
- Keep controlled inputs paired with `onChange` when `value` or `checked` is supplied.
- Supply all required props, especially `Modal.open`, `Collapse.question`, `Collapse.answer`, and `Select.options`, `Select.value`, `Select.onChange`.
- Treat `Icon.name` as a closed set and `CodeBlock` as JSX or TypeScript highlighting only.
- Import types from the package root, never from internal files.
- Do not deep-import from `animal-island-ui/lib/...` or `animal-island-ui/src/...`.

## High-Risk Pitfalls

- Do not invent variant names such as `secondary`, `outline`, or `color=\"primary\"`.
- Do not assume all size props align across components; `Switch.size` differs from `Button` and `Input`.
- Do not pass arbitrary colors to `Card.color`; use only the named `CardColor` values from the reference.
- Do not re-import the package stylesheet per component.
- Do not remove the rounded interactive styling, sharp-corner components, or override the 3D bottom shadow on `Button`, `Input`, or `Switch`.

## Escalation

Use the bundled reference for API shape and legal values. If the user asks for pixel-exact styling, animation timings, or other design details beyond the published npm API, say the bundled reference is not enough and look for the repo-only `skill/SKILL.md` or `DESIGN_PROMPT.md` if those files are available in the working project.

## Reference

- [references/AI_USAGE.md](references/AI_USAGE.md): canonical API, recipes, hard rules, and boilerplate for `animal-island-ui`.

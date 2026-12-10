# step0-shadcn-alias-stray-dir

**Type:** bug
**Step:** 0
**Date:** 2026-12-10

## Problem

After removing `baseUrl` from `frontend/tsconfig.app.json` (TypeScript 7
removed that option), running `npx shadcn@latest add ...` wrote files to a
literal directory named `@` (e.g. `frontend/@/components/ui/button.tsx`)
instead of resolving the `@/*` alias to `frontend/src/*`.

## Root cause

The shadcn CLI resolves the `@/...` alias from `components.json` via the
project's `tsconfig` `paths`. Without `baseUrl` present, the CLI's alias
resolver fell back to treating `@` as a literal path segment and created it
on disk.

## Resolution

Moved the misplaced files (`@/lib/utils.ts`, `@/hooks/use-mobile.ts`,
`@/components/ui/*.tsx`) into their correct `src/` locations by hand, deleted
the stray `@/` directory, and verified alias resolution actually works at
build time by importing `@/components/ui/button` from `App.tsx` and running
`npm run build` (TypeScript 7's `paths`-only resolution, no `baseUrl`, works
fine for `tsc -b` and `vite build` once nothing references the literal `@`
path) — confirms no regression going forward for `npx shadcn add` as long as
files aren't physically written under a literal `@`.

## Files changed

- `frontend/tsconfig.app.json` — kept `paths: {"@/*": ["./src/*"]}`, no `baseUrl`
- `frontend/src/lib/utils.ts`, `frontend/src/hooks/use-mobile.ts`,
  `frontend/src/components/ui/*.tsx` — moved from stray `@/` to `src/`
- `frontend/src/App.tsx` — added a `Button` import to prove alias resolution

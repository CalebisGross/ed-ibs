# Stage-awareness code location

The app tree is on this branch, so the pure TypeScript modules live next to the
existing stage preview code:

- `sim/src/stageAware/` (pose, IK, zones, blank)
- `sim/tests/stageAware.test.ts`

Run from `sim/`:

```bash
npm test -- tests/stageAware.test.ts
```

Design doc: `docs/explore/laser-compact/STAGE-AWARE.md`.

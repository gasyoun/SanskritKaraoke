# ARCHITECTURE — SanskritKaraoke audio Lane A closeout

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Companion to
[PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md).

## Surfaces in scope

- Lane A rows (residual roadmap, 26-08-2026 truth-pass): A1 audio rights
  fields (`audio.license`/`rights_holder`/`permission_ref`, shipped `3a31711`),
  A2 `translation.provenance` per language (same commit), A4 shared auth-state
  (`src/scripts/cloud_sync.js`, already done), A5 Telang wording BG 2.47–2.49 +
  RU attribution (done), A6 metre detector four metres (`METER_DATA.samavritta`
  + `tools/test_meter_detector.py`, verified), A7 tapping mode + Drive
  replacement (`0e2f6a4`, done), A3 OAuth scope (gated — below).
- A3 anatomy (why it is an owner act): narrowing `drive` → `drive.file` breaks
  the load path — `gdriveLoad` (app.js) lists a shared folder and downloads
  files others created (`session.json` + reciter audio); under `drive.file`,
  `files.list` returns nothing for non-app-owned files. The packet therefore
  pairs the Cloud Console scope change with a Picker-API migration and a
  teacher-workflow impact note; the act itself is the owner's.
- Lane gates the plan must not cross: Lane B waits on G2 chapter audio
  (`<verse_id>.<ext>` drop + runbook) and #42 (Anatoly's source audio +
  before/after JSON for auto-alignment); Lane C waits on Уша Санка's written
  permission — nothing built on her audio publishes before it.

## Invariants

- SK-F1 executes Lane A as it is, not as the August snapshot described it:
  drained rows get evidence, not re-implementation; a row found open on
  current `main` is executed inside Lane A scope.
- SK-F2 fence: no paywall/entitlement code in wave 1 — funnel instrumentation
  (H716) is the paid-prep ceiling until the first chapter drop.
- SK-F3 fence: credentials are never handled by the agent; the leaked-key
  revocation is tracked as a human confirmation record only.
- Validator warn-only stance on the A1 rights fields is preserved (shipped
  design decision recorded in the row note).

# IMPLEMENTATION — SanskritKaraoke audio Lane A closeout

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Companion to
[PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md).

## W1 — Lane A closeout + A3 owner packet (DeepSeek, medium)

1. Re-verify each Lane A row on current `main` with fresh evidence:
   A1 — the three BG verse JSONs carry `audio.license`/`rights_holder`/
   `permission_ref` (`SK-LIC-2026-001` refs); A2 — all 13 verse JSONs carry
   per-language `translation.provenance`; A4 — `cloud_sync.js` is the single
   auth-state runtime on student/progress/teacher pages; A5 — BG 2.47–2.49
   wording/attribution files as recorded; A6 — `tools/test_meter_detector.py`
   green for the four metres; A7 — tapping controls present and Drive
   replacement semantics as recorded in `0e2f6a4`.
2. Any row that fails re-verification is executed inside Lane A scope (the
   row's own note is the spec); a row whose failure needs a gated act (A3,
   Lane B/C inputs) is escalated in the report, not executed around.
3. A3 owner packet (dated doc): Cloud Console scope-narrowing steps,
   Picker-API migration checklist for the `gdriveLoad` shared-folder path,
   and the teacher-workflow impact statement (why the naive narrowing
   breaks it). The packet changes no OAuth state itself.
4. Update the residual roadmap rows with the 14-12-2026 re-verification
   verdicts (evidence per row) — the doc is the lane's ledger.
5. SK-F3 tracking line: record the human's GCP key-revocation confirmation
   when reported; the wave performs no credential action itself.

## Out of scope for wave 1

Lane B execution (G2/#42/G3 gated); Lane C permission chase (human); paid
build (SK-F2); groups productization; TTS integration (deliberately
unscheduled product premise).

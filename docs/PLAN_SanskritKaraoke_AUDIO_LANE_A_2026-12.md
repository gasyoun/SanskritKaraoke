# PLAN — SanskritKaraoke audio Lane A closeout (2026-12)

_Created: 14-12-2026 · Last updated: 14-12-2026_

_Dr. Mārcis Gasūns_

Staged by `/ask-batch` (December 2026 window, tranche 2) — see the staging manifest
[ASK_BATCH_STAGING_2026-12.md](https://github.com/gasyoun/Uprava/blob/main/ASK_BATCH_STAGING_2026-12.md)
in Uprava. **Nothing in this plan executes until a queued handoff is launched.**
Prior-art consumed, not rebuilt: the blocker-sorted residual roadmap
[ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md)
with its 26-08-2026 truth-pass (Lane A already drained: A1/A2 shipped in
`3a31711`, A4 already done in `cloud_sync.js`, A5/A7 closed 26-08-2026, A6
verified implemented; only A3's owner OAuth act remains); the shipped groups
data model (H8416, 27-11) and public leaderboard (#232); free-funnel CTA
instrumentation (H716).

## Layer documents

- [ROADMAP_SanskritKaraoke_2026-12.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ROADMAP_SanskritKaraoke_2026-12.md) — waves and gates
- [ARCHITECTURE_SanskritKaraoke_AUDIO_LANE_A.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ARCHITECTURE_SanskritKaraoke_AUDIO_LANE_A.md) — lane map, A3 gate anatomy, paid fence
- [IMPLEMENTATION_SanskritKaraoke_AUDIO_LANE_A.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/IMPLEMENTATION_SanskritKaraoke_AUDIO_LANE_A.md) — wave steps per handoff
- [VERIFICATION_SanskritKaraoke_AUDIO_LANE_A.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/VERIFICATION_SanskritKaraoke_AUDIO_LANE_A.md) — re-verification evidence, tests, acceptance

## Decisions taken

| # | Decision | Source |
|---|---|---|
| SK-F1 | Execute audio Lane A now — recorded against live truth: Lane A's seven items were drained by the 26-08-2026 truth-pass, so wave 1 is a closeout wave (re-verify A1/A2/A4/A5/A6/A7 evidence on current `main`, execute anything found still open, and prepare the A3 owner packet); Lane B stays gated on chapter audio (issue #42 is a named external input, not a wave-1 blocker) | MG ruling, interactive tranche-2 R1, 14-12-2026 |
| SK-F2 | Paid preparation stays capped at the existing funnel instrumentation until the first real chapter drop lands; no paywall/entitlement build ahead of the audio gate (September ruling: pedagogy now, paid later) | MG ruling, interactive tranche-2 R2, 14-12-2026 |
| SK-F3 | Revoking the leaked GCP service-account key `211c6a6e6a07` (project `sanskrit-wave`) is a human security step recorded here; no agent wave touches credentials, and the plan only tracks the human's recorded confirmation | `(default/human, not separately ruled)` |

## Wave 1 (queued handoffs)

| Handoff slug | Model tier | Deliverable |
|---|---|---|
| `sanskritkaraoke-lane-a-closeout` | DeepSeek (medium) | Re-verification of A1/A2/A4/A5/A6/A7 on current `main` with per-row evidence; execute any row found open; A3 owner packet (Cloud Console scope steps + Picker-API migration plan + teacher-workflow impact) — no OAuth change by the agent |

Later waves (not minted by this batch): Lane B1/B2 after chapter audio and
the #42 package land (G2); B3 after TG credentials exist (G3); paid-course
build after the first chapter drop (SK-F2); groups-board productization on
the shipped H8416 model, if ever prioritized over the audio lane.

## Autonomy contract

- Scope fence: Lane A closeout only. No OAuth scope change, no Cloud Console
  act, no credential handling, no paywall code (SK-F2), no publishing built on
  unpermitted audio (Lane C permission is a human gate).
- Stop policy: stop and report when re-verification contradicts the 26-08
  truth-pass on a shipped row, when A3 preparation would require touching
  credentials, or when a focused test goes red outside the diff.
- Ambiguity policy: the residual roadmap's per-row notes govern (including
  A3's recorded breakage analysis for `gdriveLoad` under `drive.file`);
  ambiguity resolves toward not touching gated acts.
- Every wave lands by PR with the repo pytest suite green (incl. the F821 gate).

## Open @DECIDE

None.

_Dr. Mārcis Gasūns_

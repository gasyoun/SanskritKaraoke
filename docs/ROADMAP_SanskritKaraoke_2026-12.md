# ROADMAP — SanskritKaraoke (2026-12 window)

_Created: 14-12-2026 · Last updated: 16-12-2026_

_Dr. Mārcis Gasūns_

Programme view for the December 2026 `/ask-batch` tranche 2. Index:
[PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/PLAN_SanskritKaraoke_AUDIO_LANE_A_2026-12.md).
Blocker-sorted detail lives in
[ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md).

| Wave | Content | Gate / trigger | State |
|---|---|---|---|
| W1 | Lane A closeout: re-verify A1/A2/A4/A5/A6/A7, execute any reopened row, A3 owner packet (SK-F1) | Verify existing A-lane evidence and prepare the owner packet. Do not wait for #42, which gates lane B only | 🟡 Re-verification pending |
| B1/B2 | First real end-to-end render + ADR-0004 alignment ingest | G2 chapter audio lands; #42 package (Anatoly source audio + before/after JSON) | ⏸ external-gated |
| B3 | Telegram publisher live | G3 credentials in `.env` | ⏸ external-gated |
| C1 | Written permission from Уша Санка for her audio | human act (Lane C) | ⏸ human-gated |
| A3 | OAuth `drive` → `drive.file` narrowing + Picker-API migration | owner Cloud Console act; packet from W1 | ⏸ owner-gated |
| Paid | Paid course build | first chapter drop landed (SK-F2) | ⏸ deferred by ruling |
| Human | Revoke leaked GCP key `211c6a6e6a07` (SK-F3) | human security step; confirmation recorded | ⏸ human step |

Background facts the roadmap assumes (measured August–December 2026, see
[.ai_state.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/.ai_state.md)
and the residual roadmap's 26-08-2026 truth-pass): Lane A drained (A1/A2 in
`3a31711`; A5 Telang BG 2.47–2.49 done; A6 metre detector verified; A7 tapping
+ Drive fix `0e2f6a4`); groups data model shipped (H8416, [#242](https://github.com/gasyoun/SanskritKaraoke/pull/242)) and public
leaderboard shipped (#232); first real chapter drop gated on chapter audio,
not code.

# ROADMAP — Sanskrit Karaoke residual, 2026H2

_Created: 18-08-2026 · Last updated: 17-12-2026 (14-12-2026 Lane A closeout re-verification, H8994)_

Index: [PLAN_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/PLAN_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md) ·
Roadmap: [ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md) ·
Architecture: [ARCHITECTURE_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/ARCHITECTURE_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md) ·
Implementation: [IMPLEMENTATION_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/IMPLEMENTATION_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md) ·
Verification: [VERIFICATION_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/VERIFICATION_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL.md) ·
Metadoc: [PLAN_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.meta.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/docs/PLAN_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.meta.md)

Every open item across the repo's living roadmaps and
[.ai_state.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/.ai_state.md), sorted by **what blocks it** rather than by
phase number. Source phases are cited so this table can be checked against them.

## Lane A — unblocked, agent-doable today

> **Truth-pass 26-08-2026 (OxAlpha `stealth/ox-alpha`, bare `/drain` pick).**
> Closer read re-verdicts five of the seven rows: A1, A2 and A4 were **already
> shipped before this table was written** (schema commit [`3a31711`](https://github.com/gasyoun/SanskritKaraoke/commit/3a31711)
> — all three audio-rights fields backfilled on the BG verses; per-language
> `translation.provenance` present in every verse JSON; [`src/scripts/cloud_sync.js`](https://github.com/gasyoun/SanskritKaraoke/blob/main/src/scripts/cloud_sync.js)
> is exactly the shared auth-state module A4 asked for — one runtime,
> `window.onAuthUpdate`, identical script tags on student/progress/teacher
> since v1.4.2). A6 verified as already implemented in `METER_DATA.samavritta`
> with a committed headless test. A3 carries a hidden product gate — see its
> row. **A5 closed later the same day (26-08-2026)** — see its row. **A7 closed
> 26-08-2026** (commit [`0e2f6a4`](https://github.com/gasyoun/SanskritKaraoke/commit/0e2f6a4))
> — see its row. Lane A is now fully drained: its only residual is A3's owner
> Cloud-Console act + Picker-API migration.

> **Re-verification 14-12-2026 (H8994 closeout wave, executed on current `main` @ `9d07b01`, 17-12-2026).**
> All six drained rows re-checked on the live tree and confirmed **verified-shipped**; none reopened.
> Fresh evidence: **A1** — only the 3 BG verse JSONs carry `audio` objects, each with
> `license=SK-LIC-2026-001`, `rights_holder=Usha Sanka`, `permission_ref=SK-LIC-2026-001/USK-2026-001..003`;
> commit `3a31711` exists in history (12-06-2026). **A2** — 58/58 `verses/data/*.json` carry
> `translation.provenance` covering every language key (0 missing); same commit. **A4** —
> `src/scripts/cloud_sync.js` is the only source calling `signInWith`/`getAuth`/`GoogleAuthProvider`;
> `cloud_sync.js` is loaded by `student.html`, `progress.html`, `teacher.html` (+ `leaderboard.html`
> import; template matches generated `student.html`). **A5** — `bhg_2_47/48/49.json` retain the
> Telang EN wording and all three RU blocks carry `attribution` «по мотивам перевода В. С. Семенцова
> (переложение; не дословный текст перевода)»; `validate_library.py` 58/58 valid (232 warnings,
> warn-only stance preserved). **A6** — all four metres registered in `METER_DATA.samavritta`
> (`vasantatilakā`, `mālinī`, `śārdūlavikrīḍita`, `sragdharā`); `tools/test_meter_detector.py`
> prints ALL CHECKS PASSED (exit 0). **A7** — tapping block (`tap-rate`, `startTapping`,
> `resetTapping`, `karaokePlay`/`karaokeStop`) present in `index.html` + `app.js`; `gdriveSave`
> carries the A7 stale-copy query/upload-first/delete + explicit-failure message; commit `0e2f6a4`
> exists (26-08-2026); `node --check src/scripts/app.js` green. **A3** — still **ESCALATED-GATED**:
> owner packet [`A3_OWNER_PACKET_GOOGLE_DRIVE_OAUTH_SCOPE_2026-12.md`](A3_OWNER_PACKET_GOOGLE_DRIVE_OAUTH_SCOPE_2026-12.md)
> prepared; no OAuth/credential state changed. **SK-F3** — leaked GCP key revocation is still
> awaiting the human's recorded confirmation (no credential action taken).

| # | Item | Source | Note |
|---|---|---|---|
| A1 | ✅ Add `audio.license`, `audio.rights_holder`, `audio.permission_ref` to the verse schema and backfill the 3 existing verses — **SHIPPED** (commit [`3a31711`](https://github.com/gasyoun/SanskritKaraoke/commit/3a31711), verified 26-08-2026) | Product roadmap Phase 0 | All three BG verses carry `SK-LIC-2026-001` refs; validator warn-only stance preserved. **14-12-2026 verdict: VERIFIED-SHIPPED** — 3/3 BG JSONs (`bhg_2_47/48/49`) carry all three `audio` fields with USK-2026-001..003 refs; no other verse has an `audio` object |
| A2 | ✅ Add `translation.provenance: human\|gemini-flash\|claude` per language — **SHIPPED** (same commit; present in all 13 verse JSONs) | Product roadmap Phase 0 | DH norm and increasingly platform policy. Machine translations must be marked. **14-12-2026 verdict: VERIFIED-SHIPPED** — 58/58 `verses/data/*.json` carry `translation.provenance` with an entry for every translation language (0 missing) |
| A3 | ⛔ Narrow OAuth scope `drive` → `drive.file` — **GATED, not agent-doable** (re-verdict 26-08-2026) | Product roadmap Phase 0 | The load path (`gdriveLoad`, app.js:6190+) lists a shared folder and downloads files OTHERS created (`session.json` + reciter audio); under `drive.file`, `files.list` returns nothing for non-app-owned files — narrowing breaks the documented teacher workflow («пользователи видят расшаренную папку», WAVE spec:80 «не drive.file!»). A function-preserving narrowing means migrating file pickup to the Google Picker API — which needs an owner Cloud-Console act (enable Picker API) plus a live acceptance test at the 2FA screen. Not "the cheapest security win" as originally scoped. **14-12-2026 verdict: ESCALATED-GATED** — owner packet [`A3_OWNER_PACKET_GOOGLE_DRIVE_OAUTH_SCOPE_2026-12.md`](A3_OWNER_PACKET_GOOGLE_DRIVE_OAUTH_SCOPE_2026-12.md) (Cloud Console steps, Picker migration checklist, teacher-workflow impact); `GDRIVE.scopes` unchanged, no OAuth/credential act |
| A4 | ✅ Consolidate Firebase auth into shared auth-state — **ALREADY DONE**: [`src/scripts/cloud_sync.js`](https://github.com/gasyoun/SanskritKaraoke/blob/main/src/scripts/cloud_sync.js) is that module (verified 26-08-2026); row was stale, citing pre-v1.4.2 `.ai_state.md` text | `.ai_state.md` Architecture | index.html intentionally has no Firebase wiring. **14-12-2026 verdict: VERIFIED-SHIPPED** — `cloud_sync.js` is the sole source calling `signInWith`/`getAuth`/`GoogleAuthProvider`; script tags on `student.html`, `progress.html`, `teacher.html` (plus `leaderboard.html` import); template copy matches generated `student.html` |
| A5 | ✅ Verify the Telang wording of BG 2.48/2.49 vs SBE vol. 8 + settle RU attribution — **DONE 26-08-2026**: EN 2.47/2.48 verbatim Telang; EN 2.49 corrected to true print wording (`bhg_2_49.json`); RU lines are pereložénija, not verbatim → all three verses carry `rights.ru.attribution` «по мотивам перевода В. С. Семенцова». Evidence: IA scans [`bhagavadgtwi00tela`](https://archive.org/details/bhagavadgtwi00tela) / [`bhagavadgtwithsa00tela`](https://archive.org/details/bhagavadgtwithsa00tela) / [`Bhagavadiita_Sementsov`](https://archive.org/details/Bhagavadiita_Sementsov); validator 13/13 | `.ai_state.md` Data/schema | Text-critical check executed against primary sources this pass. **14-12-2026 verdict: VERIFIED-SHIPPED** — three BG files retain the corrected Telang EN wording and identical RU `rights.ru.attribution` «по мотивам перевода В. С. Семенцова (переложение; не дословный текст перевода)»; `validate_library.py` 58/58 valid (232 warnings, warn-only) |
| A6 | ✅ Extend the metre detector: Mālinī, Śārdūlavikrīḍita, Vasantatilaka, Sragdharā — **VERIFIED ALREADY IMPLEMENTED** (26-08-2026): all four registered in `METER_DATA.samavritta`, round-trip + unique identification asserted by [tools/test_meter_detector.py](https://github.com/gasyoun/SanskritKaraoke/blob/main/tools/test_meter_detector.py) | `ROADMAP.md` Phase 4 | Checkbox ticked in ROADMAP.md with evidence. **14-12-2026 verdict: VERIFIED-SHIPPED** — `vasantatilakā`, `mālinī`, `śārdūlavikrīḍita`, `sragdharā` present in `METER_DATA.samavritta`; `tools/test_meter_detector.py` = ALL CHECKS PASSED (exit 0) |
| A7 | ✅ Restore tapping mode + fix Drive file replacement — **DONE 26-08-2026** (commit [`0e2f6a4`](https://github.com/gasyoun/SanskritKaraoke/commit/0e2f6a4)): tapping block restored under the Timing Editor button (`⏺ Тэппинг` / `↺ Сброс`, playback-rate select, `▶ Воспроизвести` / `■ Стоп` pair, i18n keys `tapBtn`… in ru+en, null-safe button guards) — functions were never deleted in `app.js`, only their UI entry points (removed by `7da6f15`); Drive fix: `gdriveSave` now resolves **all** same-name files in the target folder via `files.list` (`name='session.json'`-style query), uploads the replacement first and deletes every stale copy afterwards — previously only the picker-selected file was replaced, so folder-save accumulated duplicates; failed deletes are no longer silently swallowed (⚠️ message with id + HTTP status). Verified: `node --check` green, headless-Chrome DOM load with zero console errors, restored controls present post-i18n | `ROADMAP.md` Backlog | Lane A residual is now only A3's owner act. **14-12-2026 verdict: VERIFIED-SHIPPED** — tapping block + controls present in `index.html`/`app.js` (`startTapping`, `resetTapping`, `karaokePlay`, `karaokeStop`, `tap-rate`); `gdriveSave` holds the A7 stale-list/upload-first/delete loop + explicit ⚠️ failure message; `node --check src/scripts/app.js` green; commit `0e2f6a4` present |

## Lane B — specified, waiting on an artefact (G2/G3)

| # | Item | Waiting on | Ready to start when |
|---|---|---|---|
| B1 | First real end-to-end render | G2 | Chapter audio lands as `<verse_id>.<ext>`; then run the audio-drop runbook |
| B2 | ADR-0004 — ingest original audio + automatic-before JSON + human-approved-after JSON in comparison mode, per-syllable deltas, held-out evaluation recordings, then Usha-calibrated monotonic alignment replacing independent snapping | G2 | MG supplies the original audio and session JSON behind the approved `sample.mp4`. **Product gate: human review under 1 minute per clip**; ±50 ms stays a diagnostic, never the acceptance test |
| B3 | Telegram publisher live | G3 | Credentials in `.env`. IG/TikTok/YT stay parked pending platform app review |

## Lane C — one human act (G1)

| # | Item | Note |
|---|---|---|
| C1 | Written permission from Уша Санка | No agent-shaped part exists. Until it is signed and referenced in the repo, nothing built on her audio may be published |

## Deliberately not scheduled

| Item | Why |
|---|---|
| TTS integration (`ROADMAP.md` Phase 2 first open unit) | K5 — a product-premise decision, not a drain unit |
| `student.html` hidden-bridge removal | Genuinely blocked on the remaining ADR-0001 DOM dependencies (opt-wave-scale, opt-dots, `getComputedStyle` colours); listed here so it is not mistaken for Lane A |
| Everything in [MY_ROADMAP.md](https://github.com/gasyoun/SanskritKaraoke/blob/main/MY_ROADMAP.md) | K1 — a learning curriculum, not product backlog |

_Dr. Mārcis Gasūns_

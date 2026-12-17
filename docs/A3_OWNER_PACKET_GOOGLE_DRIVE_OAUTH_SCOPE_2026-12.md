# A3 owner packet — narrow Google Drive OAuth scope `drive` → `drive.file`

_Created: 14-12-2026 · Last updated: 17-12-2026_

_Prepared under H8994 (SanskritKaraoke audio Lane A closeout). Owner act only — no OAuth scope, Cloud Console state, credential, or Drive data was changed by the agent._

## Status

**GATED / ESCALATED to the project owner (Dr. Mārcis Gasūns).** The code side of A3 is not shipped
and nothing in this packet is applied to `src/scripts/app.js` yet. Requires the owner's Google Cloud
Console action and a live acceptance pass at the Google 2FA/consent screen.

Companion evidence: [`ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md`](ROADMAP_SANSKRITKARAOKE_AUDIO_GATE_RESIDUAL_2026H2.md)
(Lane A row A3) and [`ARCHITECTURE_SanskritKaraoke_AUDIO_LANE_A.md`](ARCHITECTURE_SanskritKaraoke_AUDIO_LANE_A.md).

## Why the naive narrowing breaks the load path

- Current token request: `GDRIVE.scopes = 'https://www.googleapis.com/auth/drive'` in
  [`src/scripts/app.js`](../src/scripts/app.js) (around line 5873), requested by `_gdriveRequestToken`.
- `gdriveLoad()` (around line 6192) lists the contents of a Drive folder with
  `files.list` (`'<folderId>' in parents and trashed=false`), finds `session.json` (or any `.json`)
  and a sibling audio file, and downloads files created by **other** teachers in the shared
  "Sanskrit Wave" folder.
- `gdriveSave()` (around line 6266) uses a same-name `files.list` query to find all stale copies,
  uploads the replacement first, then deletes every stale copy (the A7 fix from `0e2f6a4`).
- Under `drive.file`, Drive only exposes files that this app created or that the user explicitly
  opened through the app (Google Picker). A shared folder created outside the app yields an empty
  `files.list` result for its other-owned children, and same-name replacement cannot see/delete
  files the app did not create. Narrowing the scope without a Picker migration therefore breaks the
  documented teacher workflow.

## Cloud Console steps (owner, manual)

Perform in the Google Cloud project that owns the public OAuth web client already embedded in
`src/scripts/app.js` (`GDRIVE.clientId` / `GDRIVE.apiKey` — public browser identifiers, do not
rotate or paste secrets into the repo):

1. **Open the project:** Google Cloud Console → project selector → the project containing OAuth
   client `66648692430-60h3g4a5qa5j8iehjdojak436ph5h6n1.apps.googleusercontent.com`.
   Confirm APIs & Services → Credentials shows that Web client and the browser API key.
2. **Enable Google Picker API:** APIs & Services → Library → search "Google Picker API" → **Enable**.
   Confirm Google Drive API is also enabled. Verify both under APIs & Services → Enabled APIs.
3. **Add the narrower scope on the OAuth consent screen:** Google Auth Platform / OAuth consent
   screen → Data access (or Scopes) → add
   `https://www.googleapis.com/auth/drive.file`. Keep `.../auth/drive` during migration so the
   currently deployed app keeps working until the Picker build passes live acceptance; remove or
   stop requesting `.../auth/drive` only after cutover (removal can force re-consent / drop old
   grants).
4. **Check client origins:** Credentials → the OAuth 2.0 Web client → Authorized JavaScript origins
   include `https://gasyoun.github.io` and any local dev origin used for acceptance
   (e.g. `http://localhost:8000`). No client secret goes into the repo.
5. **Check API key restrictions:** Credentials → the browser API key → API restrictions include
   Google Picker API (and Google Drive API while it is called directly); Application restrictions
   keep HTTP-referrer limits for `https://gasyoun.github.io/*` plus the local acceptance origin.
6. **Test users (only if the consent screen is in Testing):** add the owner account and one
   second teacher account used for the shared-folder acceptance check.
7. **Record the owner confirmation** in the handoff/PR thread once scope + Picker API are enabled.
   SK-F3 (leaked GCP service-account key `211c6a6e6a07` revocation) remains a separate human
   confirmation; this packet does not touch credentials.

## Picker-API migration checklist (future code PR, after owner step 1–7)

Scope fence for this PR: docs only; the code migration must be its own gated PR and must pass the
repo pytest suite + F821 gate and a live two-account acceptance pass.

- [ ] Change `GDRIVE.scopes` to `https://www.googleapis.com/auth/drive.file`; bump/rename the cached
      token key (`gdrive_token_rw`) so legacy full-drive tokens are not reused across the cutover.
- [ ] Load the Picker library (`https://apis.google.com/js/api.js`, `gapi.load('picker', …)`, or the
      supported `google.picker` loader) only when a Drive button is clicked.
- [ ] **Load path:** open `google.picker.PickerBuilder` with the OAuth token, an app id/project
      context where required, and a DocsView that allows selecting the session JSON plus the sibling
      audio file (multi-select) or a Picker folder view. Treat the returned file IDs/names as the
      grant; download via `drive/v3/files/{id}?alt=media`. Do not assume a picked folder lets the
      app list arbitrary child files — verify that exact behaviour in live acceptance.
- [ ] **Save path:** use Picker in save/upload mode to choose the destination folder, upload the new
      `session.json` (and audio when absent), then run the same-name cleanup only over files the app
      can see/create under `drive.file`. If a teacher-owned old copy is not visible, report it to the
      teacher instead of claiming deletion; preserve the A7 upload-first + explicit-failure message.
- [ ] Move pure request/payload builders into a DOM-free module under `src/core/` (ADR-0001) and add
      offline tests; keep `node --check src/scripts/app.js` and the headless smoke green.
- [ ] Add a timeout/cancel path for the 2FA screen and clear messages for "empty Picker result"
      vs "Drive API error".
- [ ] Update the Drive help text (index.html / strings.js ru+en) to describe picking files rather
      than browsing a shared folder tree.
- [ ] Run live acceptance with two Google accounts:
      - owner account creates/opens shared folder with `session.json` + audio;
      - second teacher account loads the session + audio through Picker under `drive.file`;
      - save replaces same-name app-created `session.json` with no duplicate accumulation;
      - owner confirms no full-drive consent prompt remains after scope cutover.
- [ ] Only after all boxes pass, remove `.../auth/drive` from the OAuth consent screen.

## Teacher-workflow impact statement

- **Before (`drive`):** teachers click `Drive загрузить` / `Drive сохранить`, browse the shared
  "Sanskrit Wave" folder tree, see every `session.json` and audio file in that folder regardless of
  which teacher uploaded it, and can replace same-name files in place.
- **After `drive.file` + Picker:** the app no longer recursively lists a shared folder. A teacher
  must explicitly pick the session JSON and audio (multi-select) through Google Picker each time;
  only picked or app-created files are visible. Cross-teacher folder browsing disappears, and
  replacing a file another account created may be blocked (only app-visible copies can be deleted).
- **Net:** least-privilege security is preserved without silently breaking teachers, because the
  Picker UI replaces folder-tree browsing; instructions/help text must be updated in the same
  migration PR. Until that PR ships and passes acceptance, the full `drive` scope request stays as
  is (do not narrow it alone).

## Rollback

Revert the code PR to the `drive` scope + folder-listing dialog. Drive data is unchanged (files
remain in the same folders/IDs), and the owner can re-add the `drive` scope on the consent screen
if the Picker build is rolled back after cutover.

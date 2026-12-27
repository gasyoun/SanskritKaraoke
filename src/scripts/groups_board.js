// Group-scoped leaderboard board UI logic (H9400).
//
// Pure functions only: no DOM, no Firebase, no localStorage. Consumed by
// leaderboard.html and tested by tests/test_groups_board_ui.py via node.
//
// H8416 shipped the groups data model ({name, members[], updated_at}) and
// the pure filter filterLeaderboardByMembers() in ./groups.js. This module is
// the client-side board half:
//   - default OFF (GROUP_TOGGLE_DEFAULT === false) -> global top-20 boards
//     exactly as PR #232 shipped them;
//   - toggle ON + student belongs to >= 1 group -> only rows whose uid is in
//     the members list of the student's own group(s);
//   - a non-member / signed-out student stays on the global board.
// No new Firestore collection, no new write path.

import { filterLeaderboardByMembers, isGroupMember } from './groups.js';

// Toggle default: OFF. The global board is the shipped baseline and must stay
// byte-for-byte identical until the signed-in student explicitly opts in.
export const GROUP_TOGGLE_DEFAULT = false;

export const BOARD_LIMIT = 20;

// Keep only groups the uid is actually a member of. Defence in depth: even if
// a caller hands over a doc the rules should never have returned (for example
// a teacher read or a future query rule), non-member groups never reach the
// board filter. Also normalizes to plain {id, name, members} objects.
export function collectOwnGroups(uid, groupDocs) {
  if (!uid || !Array.isArray(groupDocs)) return [];
  const own = [];
  for (const doc of groupDocs) {
    if (!doc || typeof doc !== 'object') continue;
    const candidate = {
      id: typeof doc.id === 'string' ? doc.id : '',
      name: typeof doc.name === 'string' ? doc.name : '',
      members: Array.isArray(doc.members) ? doc.members : [],
    };
    if (isGroupMember(uid, candidate)) own.push(candidate);
  }
  return own;
}

// Union of the members lists of the student's own groups, in group order,
// de-duplicated. Non-string / empty entries are dropped, mirroring the
// documented limitation that rules cannot assert every list element is a
// string.
export function mergeGroupMembers(groups) {
  const seen = new Set();
  const members = [];
  for (const group of Array.isArray(groups) ? groups : []) {
    const list = group && Array.isArray(group.members) ? group.members : [];
    for (const uid of list) {
      if (typeof uid !== 'string' || !uid || seen.has(uid)) continue;
      seen.add(uid);
      members.push(uid);
    }
  }
  return members;
}

// Exact legacy sort from PR #232: streak descending first, then mastered
// descending taken from the already streak-sorted array (stable sort keeps
// the streak order as the tie-breaker on the mastered board). Returns copies;
// never mutates the caller's rows.
export function sortLeaderboardRows(rows) {
  const base = Array.isArray(rows) ? rows : [];
  const streakRows = [...base];
  streakRows.sort((a, b) => (Number(b.streak_days) || 0) - (Number(a.streak_days) || 0));
  const masteredRows = [...streakRows];
  masteredRows.sort((a, b) => (Number(b.mastered_count) || 0) - (Number(a.mastered_count) || 0));
  return { streakRows, masteredRows };
}

// Resolve what the two boards should render.
//   - groupOnly !== true (the default) -> untouched global rows (PR #232).
//   - groupOnly === true and the student belongs to >= 1 group -> rows
//     filtered client-side by filterLeaderboardByMembers() over the union of
//     their own groups' members, then sorted exactly like the global boards.
//   - groupOnly === true but no own group -> falls back to the global board
//     (active === false), so a non-member never sees an empty/stale board.
// Display names for the rendered rows always come from the leaderboard rows
// themselves (row.displayName); no users/{uid} read is involved.
export function resolveBoards(rows, options = {}) {
  const { groupOnly = GROUP_TOGGLE_DEFAULT, uid = null, groups = [] } = options || {};
  const base = Array.isArray(rows) ? rows : [];
  const ownGroups = collectOwnGroups(uid, groups);
  const members = mergeGroupMembers(ownGroups);
  const active = groupOnly === true && ownGroups.length > 0;
  const visible = active ? filterLeaderboardByMembers(base, members) : base;
  const { streakRows, masteredRows } = sortLeaderboardRows(visible);
  return {
    active,
    groupCount: ownGroups.length,
    groupNames: ownGroups.map((g) => g.name).filter(Boolean),
    members,
    streakRows: streakRows.slice(0, BOARD_LIMIT),
    masteredRows: masteredRows.slice(0, BOARD_LIMIT),
  };
}

// Can the signed-in student use the group toggle at all?
// enabled === true only when signed in AND a member of at least one group.
export function groupToggleState(uid, groupDocs) {
  const ownGroups = collectOwnGroups(uid, groupDocs);
  return { enabled: ownGroups.length > 0, groupCount: ownGroups.length };
}

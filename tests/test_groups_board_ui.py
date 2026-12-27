"""Offline tests for the group-scoped leaderboard board UI (H9400).

Runs src/scripts/groups_board.js under node — no network, no Firebase, no
browser — and guards leaderboard.html wiring. Pins the PR #232 global board
behaviour byte-for-byte when the group toggle is OFF (the default), and proves
the ON path is a pure client-side filter over the student's own group(s).
"""

import re
import subprocess
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
GROUPS_BOARD_JS = REPO / "src" / "scripts" / "groups_board.js"
GROUPS_JS = REPO / "src" / "scripts" / "groups.js"
LEADERBOARD_HTML = REPO / "leaderboard.html"

NODE_PROBE = r"""
import {
  GROUP_TOGGLE_DEFAULT, BOARD_LIMIT,
  collectOwnGroups, mergeGroupMembers, sortLeaderboardRows,
  resolveBoards, groupToggleState
} from 'file:///SRC_GROUPS_BOARD_JS';

const assert = (cond, msg) => { if (!cond) { console.error('FAIL: ' + msg); process.exit(1); } };

// 1. toggle default is OFF; board cap stays the shipped top-20
assert(GROUP_TOGGLE_DEFAULT === false, 'group toggle default must be OFF');
assert(BOARD_LIMIT === 20, 'board limit must stay 20');

// 2. fixture with ties + >20 rows so tie-breaking and slicing are exercised
const rows = [];
for (let i = 0; i < 25; i++) {
  rows.push({
    id: 'u' + String(i).padStart(2, '0'),
    displayName: 'Студент ' + i,
    mastered_count: i % 7,
    streak_days: i % 5,
  });
}
const fixtureCopy = JSON.stringify(rows);

// Reference implementation copied from the PR #232 leaderboard script:
// streak sort first, then mastered sort of the already streak-sorted array.
function legacyBoards(input) {
  const streakRows = [...input];
  streakRows.sort((a, b) => (Number(b.streak_days) || 0) - (Number(a.streak_days) || 0));
  const masteredRows = [...streakRows];
  masteredRows.sort((a, b) => (Number(b.mastered_count) || 0) - (Number(a.mastered_count) || 0));
  return { streakRows: streakRows.slice(0, 20), masteredRows: masteredRows.slice(0, 20) };
}

// 3. PIN: toggle OFF (and default options) -> byte-identical global boards
const legacy = legacyBoards(rows);
const off = resolveBoards(rows, { groupOnly: false, uid: 'u01', groups: [{ id: 'g1', name: 'G1', members: ['u01'] }] });
assert(off.active === false, 'OFF -> group filter inactive');
assert(JSON.stringify(off.streakRows) === JSON.stringify(legacy.streakRows), 'OFF streak board identical to PR #232');
assert(JSON.stringify(off.masteredRows) === JSON.stringify(legacy.masteredRows), 'OFF mastered board identical to PR #232');
assert(off.streakRows.length === 20 && off.masteredRows.length === 20, 'OFF boards still top-20');

const defaults = resolveBoards(rows);
assert(defaults.active === false, 'default options -> global boards');
assert(JSON.stringify(defaults.streakRows) === JSON.stringify(legacy.streakRows), 'default streak identical');
assert(JSON.stringify(defaults.masteredRows) === JSON.stringify(legacy.masteredRows), 'default mastered identical');
assert(JSON.stringify(rows) === fixtureCopy, 'input rows are never mutated');

// sortLeaderboardRows itself matches the legacy ordering
const sorted = sortLeaderboardRows(rows);
assert(JSON.stringify(sorted.streakRows) === JSON.stringify(legacyStreak(rows)), 'sort streak matches PR #232');
function legacyStreak(input) {
  const copy = [...input];
  copy.sort((a, b) => (Number(b.streak_days) || 0) - (Number(a.streak_days) || 0));
  return copy;
}

// 4. own-group collection: only docs whose members list contains the uid
const groups = [
  { id: 'g1', name: 'Āryāṣaṭ', members: ['u01', 'u02', 'u03'] },
  { id: 'g2', name: 'Druga', members: ['u04'] },
  { id: 'gX', name: 'Alien', members: ['u99'] },
];
const own = collectOwnGroups('u01', groups);
assert(own.length === 1 && own[0].id === 'g1', 'only own group collected');
assert(collectOwnGroups('u99', groups).length === 1 && collectOwnGroups('u99', groups)[0].id === 'gX', 'second member sees own group');
assert(collectOwnGroups(null, groups).length === 0, 'signed-out uid -> no groups');
assert(collectOwnGroups('u01', null).length === 0, 'missing docs -> no groups');
assert(collectOwnGroups('u01', [
  { id: 'bad', name: 'bad', members: 'u01' }, null, 42,
  { id: 'g3', name: 'Good', members: ['u01'] },
]).length === 1, 'malformed docs dropped, valid non-member doc dropped');

// mutating the returned group list must not leak a non-member group
const forged = collectOwnGroups('u01', groups);
assert(forged.every((g) => g.members.indexOf('u01') !== -1), 'only member groups survive defense in depth');

// 5. multi-group union, deduped, non-string entries dropped
const multi = collectOwnGroups('u01', [
  { id: 'g1', name: 'One', members: ['u01', 'u02'] },
  { id: 'g2', name: 'Two', members: ['u01', 'u05', 7, ''] },
  { id: 'g3', name: 'Other', members: ['u09'] },
]);
assert(multi.length === 2, 'member of two groups -> two own groups');
assert(JSON.stringify(mergeGroupMembers(multi)) === JSON.stringify(['u01', 'u02', 'u05']), 'union deduped: ' + JSON.stringify(mergeGroupMembers(multi)));
assert(mergeGroupMembers(null).length === 0, 'null groups -> empty members');

// 6. toggle ON + member -> member-only boards from rows themselves
const groupRows = [
  { id: 'u01', displayName: 'Анна', mastered_count: 3, streak_days: 4 },
  { id: 'u02', displayName: 'Борис', mastered_count: 9, streak_days: 1 },
  { id: 'u04', displayName: 'Чужой', mastered_count: 99, streak_days: 88 },
  { id: 'u05', displayName: 'Вера', mastered_count: 1, streak_days: 7 },
];
const on = resolveBoards(groupRows, {
  groupOnly: true, uid: 'u01',
  groups: [
    { id: 'g1', name: 'One', members: ['u01', 'u02'] },
    { id: 'g2', name: 'Two', members: ['u01', 'u05'] },
    { id: 'gX', name: 'Alien', members: ['u04'] },
  ],
});
assert(on.active === true, 'ON + member -> active');
assert(on.groupCount === 2, 'reports own group count');
assert(on.streakRows.map((r) => r.id).join(',') === 'u05,u01,u02', 'streak filtered+re-sorted: ' + on.streakRows.map((r) => r.id));
assert(on.masteredRows.map((r) => r.id).join(',') === 'u02,u01,u05', 'mastered filtered+re-sorted: ' + on.masteredRows.map((r) => r.id));
assert(on.streakRows.every((r) => r.id !== 'u04'), 'non-member row excluded');
assert(on.streakRows[0].displayName === 'Вера', 'names come from the leaderboard rows');

// owner is not a member of the forged/non-member group: only own groups count
const onOwnOnly = resolveBoards(groupRows, {
  groupOnly: true, uid: 'u02',
  groups: [
    { id: 'g1', name: 'One', members: ['u01', 'u02'] },
    { id: 'gX', name: 'Alien', members: ['u04'] },
  ],
});
assert(onOwnOnly.active && onOwnOnly.streakRows.map((r) => r.id).join(',') === 'u01,u02', 'non-owned group never contributes rows');

// 7. toggle ON but student in no group -> falls back to global boards
const noGroup = resolveBoards(groupRows, { groupOnly: true, uid: 'u77', groups });
assert(noGroup.active === false, 'non-member ON -> inactive fallback');
assert(JSON.stringify(noGroup.streakRows.map((r) => r.id)) === JSON.stringify(['u04', 'u05', 'u01', 'u02']), 'non-member sees global boards');

// 8. toggle ON + own group with no leaderboard rows -> active, empty boards
const emptyGroup = resolveBoards(groupRows, {
  groupOnly: true, uid: 'u88', groups: [{ id: 'gEmpty', name: 'Empty', members: ['u88', 'u77'] }],
});
assert(emptyGroup.active === true, 'member of empty-result group stays active');
assert(emptyGroup.streakRows.length === 0 && emptyGroup.masteredRows.length === 0, 'no non-member leak when group has no rows');

// 9. toggle availability: signed-in member only
assert(groupToggleState('u01', groups).enabled === true, 'member can use toggle');
assert(groupToggleState('u77', groups).enabled === false, 'non-member toggle disabled');
assert(groupToggleState(null, groups).enabled === false, 'signed-out toggle disabled');

console.log('ALL_GROUPS_BOARD_UI_TESTS_PASSED');
"""


def test_groups_board_js():
    code = NODE_PROBE.replace("file:///SRC_GROUPS_BOARD_JS", GROUPS_BOARD_JS.as_uri())
    result = subprocess.run(
        ["node", "--input-type=module", "-e", code],
        capture_output=True, text=True, timeout=30,
    )
    assert result.returncode == 0, f"node probe failed:\n{result.stdout}\n{result.stderr}"
    assert "ALL_GROUPS_BOARD_UI_TESTS_PASSED" in result.stdout, result.stdout


def test_groups_board_consumes_filter_helper():
    """The ON path must reuse H8416's filterLeaderboardByMembers, not re-implement it."""
    board_js = GROUPS_BOARD_JS.read_text(encoding="utf-8")
    assert "import { filterLeaderboardByMembers, isGroupMember } from './groups.js';" in board_js
    assert "filterLeaderboardByMembers(base, members)" in board_js, \
        "group filter must be applied to the leaderboard rows before rendering"
    groups_js = GROUPS_JS.read_text(encoding="utf-8")
    assert "export function filterLeaderboardByMembers(" in groups_js, \
        "H8416 helper stays exported"


def test_leaderboard_group_toggle_markup_defaults_off():
    html = LEADERBOARD_HTML.read_text(encoding="utf-8")
    tag = re.search(r"<input[^>]*id=\"group-toggle\"[^>]*>", html)
    assert tag, "leaderboard.html must carry the group toggle input"
    assert "checked" not in tag.group(0), "toggle must be OFF by default (no checked attribute)"
    assert "disabled" in tag.group(0), "toggle starts disabled until auth + group lookup"
    assert 'id="group-hint"' in html, "non-member hint element missing"
    assert "GROUP_TOGGLE_DEFAULT" in html and "let groupOnly = GROUP_TOGGLE_DEFAULT;" in html, \
        "page state must initialise from the OFF default constant"


def test_leaderboard_page_wires_group_boards():
    html = LEADERBOARD_HTML.read_text(encoding="utf-8")
    assert "from './src/scripts/groups_board.js';" in html, "page must import the pure board module"
    assert "resolveBoards(rows, { groupOnly, uid: currentUid, groups: ownGroups })" in html, \
        "render path must go through resolveBoards with the toggle state"
    assert "groupToggleEl.disabled = !toggle.enabled;" in html, \
        "non-members must get a disabled toggle"
    assert "Вы пока не состоите в группе" in html, "non-member hint text missing"
    # own-group docs read through the Firestore SDK
    assert "fs.collection(db, 'groups')" in html, "own-group list read missing"
    assert "fs.doc(db, 'groups', groupId)" in html, "direct own-group doc read missing"
    assert "collectOwnGroups(uid, docs)" in html, "own-group client-side membership guard missing"
    # global render markup untouched from PR #232
    assert "board-streak" in html and "board-mastered" in html
    assert "row.displayName || 'Без имени'" in html
    assert "`${row[scoreKey]} ${scoreLabel}`" in html
    assert "boardRows.slice(0, 20).forEach" in html

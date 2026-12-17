"""Text/word-anchor contract only; no audio, model download or network."""
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
from align_chapter import (  # noqa: E402
    _verse_word_tokens, distribute_by_token_windows, syllabify_verse, token_syllable_cuts,
)


class WordBoundaries(unittest.TestCase):
    def test_word_spans_and_every_syllable_window_agree(self):
        for sep in ('।', '॥', '|', '||', '\t', '\N{NO-BREAK SPACE}'):
            with self.subTest(separator=repr(sep)):
                verse = {'s1': 'अ' + sep + 'इ', 's2': 'रामः अस्ति'}
                s = syllabify_verse(verse)
                flat = s['s1'] + s['s2']
                self.assertEqual([item['syl'] for item in flat], ['a', 'i', 'rā', 'maḥ', 'as', 'ti'])
                tokens = _verse_word_tokens(verse)
                self.assertEqual(tokens, ['a', 'i', 'rāmaḥ', 'asti'])
                self.assertEqual(token_syllable_cuts(tokens, len(flat)), [0, 1, 2, 4, 6])
                ws = [(k * 2., k * 2. + 1.) for k in range(4)]
                pos = distribute_by_token_windows(s['s1'], s['s2'], tokens, ws)
                for idx, time in zip([0, 1, 2, 2, 3, 3], pos['s1'] + pos['s2'], strict=True):
                    self.assertTrue(ws[idx][0] <= time < ws[idx][1], (sep, idx, time))

    def test_numeric_ornament_owns_no_acoustic_window(self):
        self.assertEqual(_verse_word_tokens({'s1': 'अ॥१२॥इ', 's2': 'ओ॥३॥'}), ['a', 'i', 'o'])

    def test_diphthong_without_a_boundary_is_one_nucleus(self):
        verse = {'s1': 'ऐ', 's2': ''}
        self.assertEqual(_verse_word_tokens(verse), ['ai'])
        self.assertEqual([x['syl'] for x in syllabify_verse(verse)['s1']], ['ai'])


if __name__ == '__main__':
    unittest.main()

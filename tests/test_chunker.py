import unittest
from src.chunker import IntelligentChunker

class TestIntelligentChunker(unittest.TestCase):
    def setUp(self):
        self.chunker = IntelligentChunker()

    def test_extract_overlap_sentences_basic(self):
        content = "Sentence one. Sentence two. Sentence three."
        # Should return sentences from the end.
        # "Sentence three." is len 15. "Sentence two." is len 13.
        # "Sentence one." is len 13.
        # target_chars=20 should get last sentence and maybe part of second, but it splits by sentence.

        overlap = self.chunker._extract_overlap_sentences(content, 20)
        self.assertIn("Sentence three", overlap)
        self.assertIn("Sentence two", overlap)
        # It inserts 0, so order is preserved.

    def test_extract_overlap_removes_existing_overlap(self):
        content = """<!-- OVERLAP_START -->
        Old overlap content.
        <!-- OVERLAP_END -->
        Real content. Sentence A. Sentence B."""

        overlap = self.chunker._extract_overlap_sentences(content, 10)
        self.assertEqual(overlap, "Sentence B.")

    def test_extract_overlap_empty(self):
        overlap = self.chunker._extract_overlap_sentences("", 100)
        self.assertEqual(overlap, "")

    def test_extract_overlap_short_content(self):
        content = "Short."
        overlap = self.chunker._extract_overlap_sentences(content, 100)
        self.assertEqual(overlap, "Short.")

    def test_extract_overlap_respects_target_chars(self):
        # "A." (2 chars), "B." (2 chars), "C." (2 chars)
        content = "A. B. C. D. E. F."
        # target_chars=5. Should get F. (2) + E. (2) = 4 + 1 space = 5.
        overlap = self.chunker._extract_overlap_sentences(content, 5)
        # sentences reversed: F., E., D., ...
        # 1. F. (len 2). total = 3.
        # 2. E. (len 2). total = 3 + 3 = 6.
        # loop break if total >= target.
        # so if target is 5.
        # 1. F. (total=3). < 5. continue.
        # 2. E. (total=6). >= 5. break.
        # So overlap should contain E. F.

        # wait, let's trace the code:
        # for sent in reversed(sentences):
        #    if total >= target_chars: break
        #    overlap_sentences.insert(0, sent)
        #    total += len(sent) + 1

        # 1. sent="F.". total=0. >= 5 False. insert F. total = 2+1=3.
        # 2. sent="E.". total=3. >= 5 False. insert E. total = 3+3=6.
        # 3. sent="D.". total=6. >= 5 True. break.
        # Result: E. F.

        self.assertEqual(overlap, "E. F.")

if __name__ == '__main__':
    unittest.main()

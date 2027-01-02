import unittest

import connect4 as c4


class Connect4Test(unittest.TestCase):
    def test_titles_are_strict(self):
        for good in ("c4|1", "c4|7", "c4|new"):
            self.assertTrue(c4.TITLE.fullmatch(good))
        for bad in ("c4|0", "c4|8", "c4|1; rm -rf /", "C4|1", "c4|"):
            self.assertIsNone(c4.TITLE.fullmatch(bad))

    def test_bot_blocks_a_threat(self):
        state = c4.new_state()
        for col in (0, 1, 2):
            c4.drop(state["board"], col, c4.PLAYER)
        self.assertEqual(c4.bot_column(state["board"]), 3)

    def test_every_game_finishes_and_is_scored(self):
        state = c4.new_state()
        for _ in range(42):
            if state["over"]:
                break
            c4.play(state, str(c4.open_columns(state["board"])[0] + 1), "tester")
        self.assertTrue(state["over"])
        self.assertEqual(state["wins"] + state["losses"] + state["draws"], 1)

    def test_new_game_is_refused_mid_game(self):
        state = c4.new_state()
        c4.play(state, "4", "tester")
        self.assertIn("in progress", c4.play(state, "new", "tester"))

    def test_board_renders_links(self):
        text = c4.render(c4.new_state(), "o/r")
        self.assertEqual(text.count("issues/new?title=c4%7C"), 7)


if __name__ == "__main__":
    unittest.main()

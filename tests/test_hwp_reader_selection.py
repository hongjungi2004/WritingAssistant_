import unittest

from client.input.ai_grammary_text_reader import ActiveHwpReader


class HwpSelectionPositionTests(unittest.TestCase):
    def test_duplicate_selection_uses_nearest_hwp_position(self):
        reader = ActiveHwpReader.__new__(ActiveHwpReader)
        full_text = "같은 문장\n다른 줄\n같은 문장"
        selected = "같은 문장"

        start = reader._find_hwp_selection_start(
            full_text,
            selected,
            (0, 2, len(selected)),
        )

        self.assertEqual(start, full_text.rfind(selected))

    def test_rejects_full_document_xml_for_clipboard_selection(self):
        reader = ActiveHwpReader.__new__(ActiveHwpReader)
        reader._log_hwp = lambda _message: None
        full_xml = (
            "<HWPML><BODY><P><TEXT><CHAR>첫 문장</CHAR></TEXT></P>"
            "<P><TEXT><CHAR>둘째 문장</CHAR></TEXT></P></BODY></HWPML>"
        )

        self.assertFalse(
            reader._hwpml2x_selection_matches_text(full_xml, "둘째 문장")
        )


if __name__ == "__main__":
    unittest.main()

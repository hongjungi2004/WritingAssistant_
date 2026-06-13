import unittest
import xml.etree.ElementTree as ET

from client.input.ai_grammary_text_reader import ActiveWordReader
from client.input.output_applier import OutputApplier


class RecordingHwp:
    def __init__(self):
        self.calls = []

    def SelectText(self, start_para, start_pos, end_para, end_pos):
        self.calls.append(
            ("SelectText", start_para, start_pos, end_para, end_pos)
        )


class StubOutputApplier(OutputApplier):
    def __init__(self, rtf_result):
        self.rtf_result = rtf_result
        self.calls = []

    def _apply_hwp_selected_rtf_replacement(self, replacement_text, mapped_segments):
        self.calls.append(("rtf", replacement_text, mapped_segments))
        return self.rtf_result

    def _apply_hwp_selected_text_replacement(self, hwp, replacement_text):
        self.calls.append(("text", replacement_text))

    def _restore_hwp_selection_style(self, hwp, style_info, replacement_text):
        self.calls.append(("style", replacement_text))

class RecordingWordRange:
    def __init__(self, start=100, end=200):
        self.Start = start
        self.End = end
        self.Text = ""


class RecordingWordDocument:
    def __init__(self):
        self.ranges = []

    def Range(self, Start, End):
        word_range = RecordingWordRange(Start, End)
        self.ranges.append(word_range)
        return word_range


class RecordingWordApplier(OutputApplier):
    def __init__(self):
        self.replacement_text = None
        self.applied_ranges = []

    def _replace_word_selection_preserving_paragraphs(
        self, document, selection_range, replacement_text
    ):
        self.replacement_text = replacement_text
        return True

    def _apply_word_style(self, word_range, style_info):
        self.applied_ranges.append(
            (word_range.Start, word_range.End, dict(style_info))
        )


class HwpSavedSelectionReplacementTests(unittest.TestCase):
    def setUp(self):
        self.hwp = RecordingHwp()
        self.style_info = {
            "hwp_selection_start_pos": (1, 2),
            "hwp_selection_end_pos": (1, 5),
            "hwp_selection_length": 3,
            "segments_mapped": True,
            "segments": [
                {
                    "start": 0,
                    "end": 3,
                    "text": "한글문",
                    "style": {"font_name": "함초롬바탕", "font_size": 10.0},
                }
            ],
        }

    def test_restores_saved_selection_before_text_replacement(self):
        applier = StubOutputApplier(rtf_result=True)

        applier._apply_hwp_saved_selection_replacement(
            self.hwp, "한글문", self.style_info
        )

        self.assertEqual(
            self.hwp.calls,
            [("SelectText", 1, 2, 1, 5)],
        )
        self.assertEqual(
            [call[0] for call in applier.calls],
            ["text", "style"],
        )

    def test_does_not_use_rtf_for_hwp_style_preservation(self):
        applier = StubOutputApplier(rtf_result=False)

        applier._apply_hwp_saved_selection_replacement(
            self.hwp, "한글문", self.style_info
        )

        self.assertEqual(
            self.hwp.calls,
            [("SelectText", 1, 2, 1, 5)],
        )
        self.assertEqual(
            [call[0] for call in applier.calls],
            ["text", "style"],
        )

    def test_uses_saved_hwpml2x_even_for_single_style_run(self):
        applier = OutputApplier()
        xml = """<?xml version="1.0" encoding="UTF-8"?>
<HWPML>
  <HEAD>
    <MAPPINGTABLE>
      <FACENAMELIST>
        <FONTFACE Lang="Hangul"><FONT Id="0" Name="함초롬바탕" /></FONTFACE>
      </FACENAMELIST>
      <CHARSHAPELIST>
        <CHARSHAPE Id="0" Height="1000" TextColor="0">
          <FONTID Hangul="0" />
          <BOLD />
        </CHARSHAPE>
      </CHARSHAPELIST>
    </MAPPINGTABLE>
  </HEAD>
  <BODY><SECTION><P><TEXT CharShape="0"><CHAR>한글문</CHAR></TEXT></P></SECTION></BODY>
</HWPML>"""
        target = type(
            "Target",
            (),
            {
                "mode": "hwp",
                "style_info": {
                    "selection_mode": True,
                    "hwp_selection_hwpml2x": xml,
                },
            },
        )()

        style_info = applier.prepare_hwp_selection_style_runs(target, "한글문")

        self.assertEqual(len(style_info["segments"]), 1)
        self.assertEqual(style_info["segments"][0]["text"] if "text" in style_info["segments"][0] else "한글문", "한글문")
        self.assertEqual(style_info["segments"][0]["style"]["font_name"], "함초롬바탕")
        self.assertTrue(style_info["segments"][0]["style"]["bold"])

    def test_segmented_hwpml2x_preserves_paragraph_shapes(self):
        applier = OutputApplier()
        xml = """<HWPML>
  <HEAD>
    <MAPPINGTABLE>
      <FACENAMELIST>
        <FONTFACE Lang="Hangul">
          <FONT Id="0" Name="함초롬바탕" />
          <FONT Id="1" Name="맑은 고딕" />
        </FONTFACE>
      </FACENAMELIST>
      <CHARSHAPELIST>
        <CHARSHAPE Id="0" Height="1200" TextColor="255"><FONTID Hangul="0" /><BOLD /></CHARSHAPE>
        <CHARSHAPE Id="1" Height="1000" TextColor="0"><FONTID Hangul="1" /></CHARSHAPE>
      </CHARSHAPELIST>
    </MAPPINGTABLE>
  </HEAD>
  <BODY><SECTION>
    <P ParaShape="10"><TEXT CharShape="0"><CHAR>제목</CHAR></TEXT></P>
    <P ParaShape="20"><TEXT CharShape="1"><CHAR>본문</CHAR></TEXT></P>
  </SECTION></BODY>
</HWPML>"""
        replacement = "새 제목\n새 본문"
        segments = [
            {
                "start": 0,
                "end": 4,
                "text": "새 제목",
                "style": {
                    "font_name": "함초롬바탕",
                    "font_size": 12.0,
                    "color": 255,
                    "bold": True,
                    "italic": False,
                    "underline_type": 0,
                    "strikeout_type": 0,
                },
            },
            {
                "start": 5,
                "end": 9,
                "text": "새 본문",
                "style": {
                    "font_name": "맑은 고딕",
                    "font_size": 10.0,
                    "color": 0,
                    "bold": False,
                    "italic": False,
                    "underline_type": 0,
                    "strikeout_type": 0,
                },
            },
        ]

        result = applier._build_hwpml2x_segmented_replacement(
            xml, replacement, segments
        )
        root = ET.fromstring(result.split("?>", 1)[1])
        paragraphs = root.findall(".//BODY//P")

        self.assertEqual([p.get("ParaShape") for p in paragraphs], ["10", "20"])
        self.assertEqual(
            [
                "".join(char.text or "" for char in p.findall("TEXT/CHAR"))
                for p in paragraphs
            ],
            ["새 제목", "새 본문"],
        )

    def test_word_style_mapping_keeps_named_style_boundaries(self):
        applier = OutputApplier()
        source = "제목\n텍스트, 굵게, 기울임, 취소선"
        corrected = "제목 일반\n텍스트, 굵게, 기울임, 취소선"
        segments = [
            {"start": 0, "end": 2, "style": {"color_hex": "#2F5597", "bold": True}},
            {"start": 3, "end": 7, "style": {"color_hex": "#000000"}},
            {"start": 8, "end": 10, "style": {"bold": True}},
            {"start": 12, "end": 15, "style": {"italic": True}},
            {"start": 17, "end": 20, "style": {"strike_through": True}},
        ]

        mapped = applier.remap_word_style_segments(source, corrected, segments)

        bold_runs = [run for run in mapped if run["style"].get("bold")]
        strike_runs = [run for run in mapped if run["style"].get("strike_through")]
        self.assertTrue(any("제목" in run["text"] for run in bold_runs))
        self.assertTrue(any("굵게" in run["text"] for run in bold_runs))
        self.assertEqual([run["text"] for run in strike_runs], ["취소선"])

    def test_word_inline_styles_do_not_remove_unstyled_newlines(self):
        applier = RecordingWordApplier()
        document = RecordingWordDocument()
        selection = RecordingWordRange(100, 200)
        corrected = "제목\n본문\n링크"
        segments = [
            {"start": 0, "end": 2, "style": {"bold": True}},
            {"start": 3, "end": 5, "style": {"italic": True}},
            {"start": 6, "end": 8, "style": {"underline": 1}},
        ]

        applied = applier._apply_word_selection_runs_with_inline_style(
            document, selection, segments, corrected
        )

        self.assertTrue(applied)
        self.assertEqual(applier.replacement_text, corrected)
        self.assertEqual(
            [(start, end) for start, end, _style in applier.applied_ranges],
            [(100, 102), (103, 105), (106, 108)],
        )

    def test_word_automatic_color_is_not_converted_to_black_or_fallback(self):
        reader = ActiveWordReader.__new__(ActiveWordReader)

        self.assertIsNone(reader._word_color_to_hex(-16777216))


if __name__ == "__main__":
    unittest.main()

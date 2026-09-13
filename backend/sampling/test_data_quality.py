"""合格题池：缺图/缺表筛选与题干长度控制。"""

from __future__ import annotations

import unittest

from sampling.data_quality import build_eligible_pool, find_visual_ref_hits


def _item(
    mwp_id: int,
    text: str,
    *,
    level: str = "易",
    score: float | None = 1.0,
    answer_quality: str = "exact",
    rank: int = 1,
) -> dict:
    return {
        "id": mwp_id,
        "raw_text": text,
        "level5": level,
        "composite_score": score,
        "rank": rank,
        "answer_quality": answer_quality,
    }


def _eligible_ids(result) -> set[int]:
    return {int(item["id"]) for item in result.eligible_items}


class FindVisualRefHitsTest(unittest.TestCase):
    def test_figure_and_table_keywords(self):
        self.assertIn("如图", find_visual_ref_hits("如图，两人沿正方形行走。"))
        self.assertIn("图中", find_visual_ref_hits("图中信息如下：现价 11.2 元。"))
        self.assertIn("根据图", find_visual_ref_hits("根据图中提供的信息求 a 的值。"))
        self.assertIn("如下表", find_visual_ref_hits("数据如下表所示，求平均值。"))

    def test_does_not_match_book_or_geometry_words(self):
        self.assertEqual(find_visual_ref_hits("图书角原来有图书多少册？"), [])
        self.assertEqual(find_visual_ref_hits("一个长方形长 10 厘米、宽 5 厘米，求面积。"), [])


class BuildEligiblePoolVisualAndLengthTest(unittest.TestCase):
    def test_excludes_figure_and_table_keeps_plain_geometry(self):
        result = build_eligible_pool(
            [
                _item(1, "如图，是某超市洗发水的价格标签，现价 16 元，原价是多少？"),
                _item(2, "根据图中提供的信息：1 暖瓶和 1 个杯子共 43 元。"),
                _item(3, "某班成绩如下表，求平均分。"),
                _item(4, "一个长方形长 10 厘米、宽 5 厘米，求它的面积。"),
            ]
        )
        self.assertEqual(_eligible_ids(result), {4})
        self.assertEqual(result.visual_ref_excluded_count, 3)
        types = {i.mwp_id: i.issue_type for i in result.issues}
        self.assertEqual(types[1], "visual_ref_excluded")
        self.assertEqual(types[2], "visual_ref_excluded")
        self.assertEqual(types[3], "visual_ref_excluded")

    def test_length_130_kept_131_dropped(self):
        keep = "甲" * 130
        drop = "乙" * 131
        result = build_eligible_pool([_item(1, keep), _item(2, drop)], max_text_length=130)
        self.assertEqual(_eligible_ids(result), {1})
        self.assertEqual(result.text_too_long_count, 1)
        issue = next(i for i in result.issues if i.mwp_id == 2)
        self.assertEqual(issue.issue_type, "text_too_long")
        self.assertIn("length=131 > 130", issue.detail)

    def test_unlimited_length_when_max_is_none_or_zero(self):
        long_text = "丙" * 200
        for limit in (None, 0):
            with self.subTest(max_text_length=limit):
                result = build_eligible_pool([_item(1, long_text)], max_text_length=limit)
                self.assertEqual(_eligible_ids(result), {1})
                self.assertEqual(result.text_too_long_count, 0)

    def test_existing_format_diff_and_empty_text_still_excluded(self):
        result = build_eligible_pool(
            [
                _item(1, "一个长方形长 10 厘米。", answer_quality="format_diff"),
                _item(2, "   "),
                _item(3, "一个正方形边长 4 厘米，求周长。"),
            ]
        )
        self.assertEqual(_eligible_ids(result), {3})
        types = {i.issue_type for i in result.issues}
        self.assertIn("format_diff_excluded", types)
        self.assertIn("empty_raw_text", types)

    def test_visual_filter_can_be_disabled(self):
        result = build_eligible_pool(
            [_item(1, "如图，求阴影部分面积。")],
            exclude_visual_refs=False,
        )
        self.assertEqual(_eligible_ids(result), {1})
        self.assertEqual(result.visual_ref_excluded_count, 0)


if __name__ == "__main__":
    unittest.main()

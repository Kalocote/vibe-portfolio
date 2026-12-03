"""summarize.py 的单元测试：读取、统计、容错"""

import logging
import tempfile
import unittest
from pathlib import Path

from openpyxl import Workbook

from summarize import (
    DEFAULT_FOLDER,
    build_html,
    make_sheet_rows,
    parse_args,
    read_csv,
    read_xlsx,
    scan,
)

# 测试时静音日志：故意造的坏文件会记 ERROR，那不是测试失败
logging.disable(logging.CRITICAL)


def sheet(name="1月", state="visible", rows=0, cols=0, header=None):
    """造一个工作表统计结果，省掉重复字段"""
    return {
        "name": name,
        "state": state,
        "rows": rows,
        "cols": cols,
        "header": header or [],
    }


class MakeSheetRowsTests(unittest.TestCase):
    """测试单张工作表的 HTML 行"""

    def test_生成一行(self):
        rows = make_sheet_rows([sheet(rows=3, cols=2, header=["产品", "销量"])])
        self.assertIn("<td>1月</td>", rows)
        self.assertIn("<td>3</td>", rows)
        self.assertIn("产品 | 销量", rows)

    def test_转义特殊字符(self):
        rows = make_sheet_rows([sheet(name="<1月>", cols=1, header=["<b>"])])
        self.assertIn("&lt;1月&gt;", rows)
        self.assertIn("&lt;b&gt;", rows)
        self.assertNotIn("<1月>", rows)

    def test_空列表返回空字符串(self):
        self.assertEqual(make_sheet_rows([]), "")


class BuildHtmlTests(unittest.TestCase):
    """测试报告的总数统计和分组"""

    def setUp(self):
        self.data = [{
            "name": "数据.xlsx",
            "sheets": [
                sheet(name="1月", rows=3, cols=2, header=["产品", "销量"]),
                sheet(name="计算表", state="hidden", rows=1, cols=1, header=["x"]),
            ],
        }]

    def test_统计文件工作表行数(self):
        html = build_html(self.data)
        self.assertIn("文件 1 个", html)
        self.assertIn("工作表 2 个", html)
        self.assertIn("数据行 4 行", html)

    def test_隐藏表放进折叠区(self):
        html = build_html(self.data)
        self.assertIn("1 个隐藏工作表", html)
        self.assertIn("<details>", html)

    def test_文件名转义(self):
        html = build_html([{"name": "<坏名>.xlsx", "sheets": []}])
        self.assertIn("&lt;坏名&gt;.xlsx", html)
        self.assertNotIn("<坏名>.xlsx", html)


class ReadCsvTests(unittest.TestCase):
    """测试 CSV 读取"""

    def test_统计行数和列数(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "数据.csv"
            path.write_text("产品,销量\n产品3,99\n产品4,88\n", encoding="utf-8")

            sheets = read_csv(path)

            self.assertEqual(len(sheets), 1)
            self.assertEqual(sheets[0]["name"], "单表")
            self.assertEqual(sheets[0]["rows"], 2)
            self.assertEqual(sheets[0]["cols"], 2)
            self.assertEqual(sheets[0]["header"], ["产品", "销量"])

    def test_能读带BOM的文件(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "带BOM.csv"
            path.write_text("\ufeff产品,销量\n产品3,99\n", encoding="utf-8")

            sheets = read_csv(path)

            self.assertEqual(sheets[0]["header"], ["产品", "销量"])

    def test_空文件不崩溃(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "空.csv"
            path.write_text("", encoding="utf-8")

            sheets = read_csv(path)

            self.assertEqual(sheets[0]["rows"], 0)
            self.assertEqual(sheets[0]["cols"], 0)
            self.assertEqual(sheets[0]["header"], [])


class ReadXlsxTests(unittest.TestCase):
    """测试 Excel 读取（现场造一个带隐藏表的文件）"""

    def test_统计行列并识别隐藏表(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / "数据.xlsx"
            wb = Workbook()
            ws = wb.active
            ws.title = "1月"
            ws.append(["产品", "销量"])
            ws.append(["产品3", 99])
            ws.append(["产品4", 88])

            hidden = wb.create_sheet("计算表")
            hidden.append(["中间值"])
            hidden.append([42])
            hidden.sheet_state = "hidden"

            wb.save(path)
            wb.close()

            sheets = read_xlsx(path)
            by_name = {s["name"]: s for s in sheets}

            self.assertEqual(by_name["1月"]["rows"], 2)
            self.assertEqual(by_name["1月"]["cols"], 2)
            self.assertEqual(by_name["1月"]["state"], "visible")
            self.assertEqual(by_name["计算表"]["state"], "hidden")
            self.assertEqual(by_name["1月"]["header"], ["产品", "销量"])


class ScanTests(unittest.TestCase):
    """测试扫描时的容错行为"""

    def test_坏文件不中断扫描(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / "正常.csv").write_text("产品,销量\n产品3,99\n", encoding="utf-8")
            (folder / "坏.csv").write_bytes(b"\xff\xfe\x00")

            results, failed = scan(folder)

            self.assertEqual(len(results), 1)
            self.assertEqual(results[0]["name"], "正常.csv")
            self.assertEqual(failed, ["坏.csv"])

    def test_跳过隐藏文件和非表格文件(self):
        with tempfile.TemporaryDirectory() as d:
            folder = Path(d)
            (folder / ".隐藏.csv").write_text("a\n1\n", encoding="utf-8")
            (folder / "说明.txt").write_text("不是表格", encoding="utf-8")

            results, failed = scan(folder)

            self.assertEqual(results, [])
            self.assertEqual(failed, [])


class ParseArgsTests(unittest.TestCase):
    """测试命令行参数解析"""

    def test_省略文件夹时用默认值(self):
        args = parse_args([])
        self.assertEqual(args.folder, DEFAULT_FOLDER)

    def test_指定文件夹时用指定的(self):
        args = parse_args(["~/Downloads"])
        self.assertEqual(args.folder, Path("~/Downloads"))


if __name__ == "__main__":
    unittest.main()

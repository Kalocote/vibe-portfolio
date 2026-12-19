"""common.py 的单元测试：日志轮转与分级"""

import logging
import tempfile
import unittest
from pathlib import Path
from logging.handlers import RotatingFileHandler

import common
from common import PROJECT_ROOT, build_handlers


class BuildHandlersTests(unittest.TestCase):
    """测试日志的两个出口"""

    def setUp(self):
        # 其他测试模块会全局静音日志；这里要真的写文件，先临时打开
        logging.disable(logging.NOTSET)

    def tearDown(self):
        logging.disable(logging.CRITICAL)

    def test_文件记录INFO_终端只记录WARNING(self):
        with tempfile.TemporaryDirectory() as d:
            file_handler, console_handler = build_handlers(Path(d) / "test.log")

            self.assertIsInstance(file_handler, RotatingFileHandler)
            self.assertEqual(file_handler.level, logging.INFO)
            self.assertEqual(console_handler.level, logging.WARNING)

            file_handler.close()

    def test_超过大小后自动轮转并限制备份数量(self):
        with tempfile.TemporaryDirectory() as d:
            log = Path(d) / "test.log"
            file_handler, _ = build_handlers(log, max_bytes=200, backup_count=2)

            test_logger = logging.getLogger("test_common_rotate")
            test_logger.setLevel(logging.INFO)
            test_logger.propagate = False
            test_logger.addHandler(file_handler)
            try:
                for i in range(30):
                    test_logger.info("第 %03d 行：一段足够长的内容，用来触发日志轮转", i)
            finally:
                test_logger.removeHandler(file_handler)
                file_handler.close()

            names = sorted(p.name for p in Path(d).iterdir())
            self.assertIn("test.log", names)
            self.assertIn("test.log.1", names)
            self.assertIn("test.log.2", names)
            # 备份最多 2 个：主文件 + .1 + .2，更早的直接删掉
            self.assertEqual(len(names), 3)


class DefaultFolderTests(unittest.TestCase):
    """默认文件夹必须在新克隆里可用"""

    def test_默认文件夹锚定项目根目录且真实存在(self):
        self.assertEqual(PROJECT_ROOT, Path(common.__file__).resolve().parent)
        self.assertEqual(
            common.DEFAULT_FOLDER,
            PROJECT_ROOT / "测试下载" / "表格样例",
        )
        self.assertTrue(common.DEFAULT_FOLDER.is_dir())


if __name__ == "__main__":
    unittest.main()

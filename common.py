"""表格工具共用的配置和日志设置"""

from pathlib import Path
import logging

# 默认扫描的文件夹：search_tables.py 和 summarize.py 共用
DEFAULT_FOLDER = Path.home() / "vibe" / "测试下载" / "表格样例"


def setup_logging(log_file):
    """日志写文件；终端只在出错时显示，不干扰正常结果输出"""
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")

    file_handler = logging.FileHandler(log_file, encoding="utf-8")
    file_handler.setLevel(logging.INFO)          # 文件里记全部
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)   # 终端只显示警告和错误
    console_handler.setFormatter(fmt)

    logging.basicConfig(level=logging.INFO, handlers=[file_handler, console_handler])

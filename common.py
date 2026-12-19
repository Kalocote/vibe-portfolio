"""表格工具共用的配置和日志设置"""

from pathlib import Path
import logging
from logging.handlers import RotatingFileHandler

# 默认扫描的文件夹：锚定项目根目录，新克隆里也能直接用
PROJECT_ROOT = Path(__file__).resolve().parent
DEFAULT_FOLDER = PROJECT_ROOT / "测试下载" / "表格样例"

# 日志轮转：单个文件超过 1 MB 就换新文件，保留 3 个旧文件
LOG_MAX_BYTES = 1 * 1024 * 1024
LOG_BACKUP_COUNT = 3


def build_handlers(log_file, max_bytes=LOG_MAX_BYTES, backup_count=LOG_BACKUP_COUNT):
    """构造日志的两个出口；拆出来是为了能单独测试轮转行为"""
    fmt = logging.Formatter("%(asctime)s [%(levelname)s] %(message)s", "%H:%M:%S")

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=max_bytes,
        backupCount=backup_count,
        encoding="utf-8",
    )
    file_handler.setLevel(logging.INFO)          # 文件里记全部
    file_handler.setFormatter(fmt)

    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.WARNING)   # 终端只显示警告和错误
    console_handler.setFormatter(fmt)

    return [file_handler, console_handler]


def setup_logging(log_file):
    """日志写文件；终端只在出错时显示，不干扰正常结果输出"""
    logging.basicConfig(level=logging.INFO, handlers=build_handlers(log_file))

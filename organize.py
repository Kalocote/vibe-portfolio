from pathlib import Path
from datetime import datetime
import argparse
import shutil
import sys

# 扩展名 → 分类；不认识的归到"其他"
RULES = {
    ".png": "图片",
    ".heic": "图片",
    ".jpg": "图片",
    ".jpeg": "图片",
    ".pdf": "文档",
    ".pptx": "PPT",
    ".xlsx": "表格",
    ".csv": "表格",
    ".zip": "压缩包",
    ".app": "应用",
}

DEFAULT_FOLDER = Path.home() / "Downloads"


def classify(name):
    """按扩展名决定分类"""
    return RULES.get(Path(name).suffix.lower(), "其他")


def move_one(path, folder):
    """移动一个文件，返回 'moved' / 'skipped' / 'failed'"""
    kind = classify(path.name)
    target_dir = folder / kind
    target_dir.mkdir(exist_ok=True)

    target_file = target_dir / path.name
    if target_file.exists():
        print("跳过，(已存在):", path.name)
        return "skipped"

    try:
        shutil.move(path, target_file)
    except OSError as e:
        print("移动失败：", path.name, "，原因：", e)
        return "failed"

    print("已移动: ", path.name, "->", kind)
    return "moved"


def organize(folder):
    """整理文件夹，返回移动/跳过/失败的个数"""
    stats = {"moved": 0, "skipped": 0, "failed": 0}

    for f in list(folder.iterdir()):
        if f.name.startswith("."):
            continue
        # 普通文件夹（.app 除外）不处理
        if f.is_dir() and f.suffix.lower() != ".app":
            continue
        stats[move_one(f, folder)] += 1

    return stats


def parse_args(argv=None):
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="按扩展名整理文件夹（默认：下载文件夹）"
    )
    parser.add_argument(
        "folder",
        nargs="?",
        type=Path,
        default=DEFAULT_FOLDER,
        help="要整理的文件夹（默认：下载文件夹）",
    )
    return parser.parse_args(argv)


def main(argv=None):
    """命令行入口；返回退出码"""
    args = parse_args(argv)
    folder = args.folder.expanduser()

    print("=== 运行时间:", datetime.now(), "===")

    if not folder.exists():
        print("文件夹不存在:", folder)
        return 1

    stats = organize(folder)

    print(
        "完成: 移动", stats["moved"],
        "个 · 跳过", stats["skipped"],
        "个 · 失败", stats["failed"], "个",
    )
    return 0 if stats["failed"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())

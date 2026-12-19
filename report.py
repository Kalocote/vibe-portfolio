from pathlib import Path
import sys
import logging
from html import escape

from common import setup_logging

# 会变的东西集中放在这里
SOURCE_LOG = Path.home() / "vibe" / "organize.log"
REPORT_FILE = Path.home() / "vibe" / "report.html"
LOG_FILE = Path.home() / "vibe" / "report.log"

logger = logging.getLogger("report")


def parse_moves(text):
    """从整理日志里提取 (文件名, 分类)，跳过格式不对的行"""
    moves = []

    for line in text.splitlines():
        if not line.startswith("已移动"):
            continue

        # 文件名本身可以包含 " -> "，分类不会，所以按最后一个箭头切分
        name, sep, kind = line.rpartition(" -> ")
        if not sep:
            logger.warning("跳过格式不对的行: %s", line)
            continue

        # 只去掉行首前缀，避免文件名里再次出现该子串时被误删
        prefix = "已移动:"
        if name.startswith(prefix):
            name = name[len(prefix):]
        name = name.strip()
        kind = kind.strip()
        if not name or not kind:
            logger.warning("跳过内容不完整的行: %s", line)
            continue

        moves.append((name, kind))

    return moves


def desensitize(moves):
    """脱敏：真实文件名换成编号，只保留扩展名和分类"""
    safe_moves = []

    for i, (name, kind) in enumerate(moves, start=1):
        suffix = Path(name).suffix or ""
        safe_moves.append((f"文件_{i:02d}{suffix}", kind))

    return safe_moves


def count_kinds(safe_moves):
    """统计每个分类各有多少个文件"""
    counts = {}

    for name, kind in safe_moves:
        counts[kind] = counts.get(kind, 0) + 1

    return counts


def build_html(safe_moves, counts):
    """把脱敏后的记录拼成完整的 HTML 报告"""
    rows = ""
    for name, kind in safe_moves:
        rows += f"<tr><td>{escape(name)}</td><td>{escape(kind)}</td></tr>"

    summary = ""
    for kind, n in counts.items():
        summary += f'<span class="tag">{escape(kind)} · {n}</span> '

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>整理报告</title>
<link rel="stylesheet" href="style.css">
</head>
<body>

<nav class="topbar">
    <div class="topbar-inner">
        <a href="home.html">我的小作品</a>
        <button id="themeBtn">深色</button>
    </div>
</nav>

<div class="wrap-narrow page-body">
    <div class="page-head">
        <h1>整理报告</h1>
        <p>下载文件夹的自动整理记录</p>
    </div>
    <div class="card">
        <p class="muted" style="margin: 0;">共整理 {len(safe_moves)} 个文件</p>
        <div class="stats">{summary}</div>
        <table class="data-table">
        <tr><th>文件名</th><th>归档到</th></tr>
        {rows}
        </table>
    </div>
</div>

<script src="theme.js"></script>
</body>
</html>
"""
    return html


def main():
    """读取整理日志，生成脱敏报告；返回退出码"""
    setup_logging(LOG_FILE)

    try:
        text = SOURCE_LOG.read_text(encoding="utf-8")
    except OSError as e:
        logger.error("读取整理日志失败 %s: %s", SOURCE_LOG, e)
        print("读取整理日志失败:", e)
        return 1

    moves = parse_moves(text)
    safe_moves = desensitize(moves)
    counts = count_kinds(safe_moves)
    html = build_html(safe_moves, counts)

    try:
        REPORT_FILE.write_text(html, encoding="utf-8")
    except OSError as e:
        logger.error("写入报告失败 %s: %s", REPORT_FILE, e)
        print("写入报告失败:", e)
        return 1

    logger.info("生成报告: %d 条记录", len(safe_moves))
    print("已生成脱敏版 report.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())

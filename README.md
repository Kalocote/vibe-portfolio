# vibe-portfolio

[![tests](https://github.com/Kalocote/vibe-portfolio/actions/workflows/tests.yml/badge.svg)](https://github.com/Kalocote/vibe-portfolio/actions/workflows/tests.yml)

从零开始学 vibe coding 的记录。这里放着我这段时间做的网页和 Python 小工具。

在线预览：https://kalocote.github.io/vibe-portfolio/

## 网页

- **index.html** — 站点根路径，自动跳转到导航首页 home.html
- **home.html** — 导航首页，苹果风格，深浅色切换
- **intro.html** — 我的第一个网页，记录最初学到的东西
- **report.html** — 下载文件夹的整理报告（由 report.py 生成）

待办清单已独立为仓库 [vibe-todo](https://github.com/Kalocote/vibe-todo)，线上地址：https://kalocote.github.io/vibe-todo/ ；本站 `home.html` 的入口会跳到独立站。

## Python 工具

- **organize.py** — 按扩展名整理下载文件夹，launchd 定时运行
- **summarize.py** — 批量统计 Excel/CSV 的行列数和表头
- **search_tables.py** — 在表格里搜关键词，隐藏工作表单独归类
- **report.py** — 读整理日志生成脱敏报告
- **common.py** — 两个表格工具共用的默认路径和日志设置
- **guess.py / hello.py / trytest.py** — 早期练习

## 运行

Excel 相关工具依赖 openpyxl，用虚拟环境：

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python search_tables.py 关键词 [文件夹]
.venv/bin/python summarize.py [文件夹]

# 跑全部测试（自动发现 test_*.py）
.venv/bin/python -m unittest discover -v
```

不传文件夹时，默认扫描仓库内的 `测试下载/表格样例`；这个目录已用 `.gitkeep` 占位，把要扫描的表格放进去即可，生成的报告也写在这里且不进仓库。

`search_tables.py -h` 可以查看完整参数说明。运行日志写在 `search.log`（不进仓库）。

Python 用 ruff 做静态检查，配置在 `pyproject.toml`：

```bash
.venv/bin/pip install -r requirements-dev.txt
.venv/bin/ruff check .
```

CI 会在 push / PR 时自动跑测试与 ruff 检查。

## 一些习惯

- 一个脚本一个职责，Excel 统计和搜索分成两个工具
- 真实数据不进仓库：日志、测试文件夹、生成的报告都在 .gitignore 里
- 日志自动轮转：单个文件超过 1 MB 换新文件，保留 3 个备份
- push 后 GitHub Actions 自动跑全部测试，README 上的徽章显示结果
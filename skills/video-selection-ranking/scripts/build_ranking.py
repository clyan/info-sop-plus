#!/usr/bin/env python3
"""视频选品排名 skill · 一键构建（跨平台 Windows / macOS / Linux）

用法（在任意工作目录执行均可）：
    python build_ranking.py <源表.xlsx> <类目关键词> <输出.xlsx> [ranks.json]

示例：
    python build_ranking.py /path/个护1211-13.xlsx 洗发水 洗发水类目视频排行榜.xlsx
    python build_ranking.py /path/个护1211-13.xlsx ALL 全类目排行榜.xlsx ranks_all.json

做的事：
    1. 调 rank.py 做排名分析，产出 ranks.json（默认当前工作目录）
    2. 把 ranks.json 复制到 assets/ranks.json（spec 模板固定从这里读）
    3. 定位 buildxlsx.mjs 引擎，node 加载 spec 生成 xlsx

引擎定位优先级：
    1. 环境变量 BUILDXLSX_ENGINE
    2. Path.home()/.workbuddy/plugins/cache/... 通配搜索（Win/Mac/Linux 通用）

依赖：Python 3 + Node.js。仅标准库，无需 openpyxl。
"""
import os
import sys
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL_DIR = HERE.parent
ASSETS = SKILL_DIR / "assets"
SPEC = ASSETS / "ranking_spec.mjs"


def find_engine():
    """定位 buildxlsx.mjs，跨平台。"""
    env = os.environ.get("BUILDXLSX_ENGINE")
    if env and Path(env).is_file():
        return Path(env)

    base = Path.home() / ".workbuddy" / "plugins" / "cache" / "workbuddy-builtin" / "workbuddy-sheetagent"
    if base.exists():
        # rglob 跨平台递归匹配，兼容插件版本号目录
        hits = [p for p in base.rglob("buildxlsx.mjs")
                if p.parent.name == "scripts" and p.parent.parent.name == "workbuddy-sheet-generation"]
        if hits:
            return hits[0]
    return None


def main():
    if len(sys.argv) < 4:
        print(__doc__)
        sys.exit(1)

    src = Path(sys.argv[1])
    category = sys.argv[2]
    out = Path(sys.argv[3])
    ranks = Path(sys.argv[4]) if len(sys.argv) > 4 else Path("ranks.json")

    if not src.is_file():
        print(f"错误：源表不存在: {src}", file=sys.stderr)
        sys.exit(2)

    print(f"==> [1/2] 排名分析: {src} / 类目={category}")
    subprocess.run(
        [sys.executable, str(HERE / "rank.py"), str(src), category, str(ranks)],
        check=True,
    )

    engine = find_engine()
    if engine is None:
        print("错误：未找到建表引擎 buildxlsx.mjs。请安装 workbuddy-sheetagent 插件，"
              "或用环境变量 BUILDXLSX_ENGINE 指定其路径。", file=sys.stderr)
        sys.exit(3)

    # spec 固定读 assets/ranks.json，先把本次数据放到位
    shutil.copyfile(ranks, ASSETS / "ranks.json")

    print(f"==> [2/2] 构建 Excel: {out}")
    subprocess.run(["node", str(engine), str(SPEC), str(out)], check=True)

    print(f"==> 完成: {out}")


if __name__ == "__main__":
    main()

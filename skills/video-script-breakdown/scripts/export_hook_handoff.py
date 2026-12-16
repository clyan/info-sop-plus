"""将单条视频的 hook_spec.json 导出为剪辑衔接单 Excel。"""
import argparse
import os
from pathlib import Path
import subprocess
import tempfile


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("spec", type=Path, help="hook_spec.json 路径")
    parser.add_argument("--out", type=Path, help="默认写到 JSON 同目录的钩子剪辑衔接单.xlsx")
    args = parser.parse_args()
    output = args.out or args.spec.with_name("钩子剪辑衔接单.xlsx")
    if output.suffix.lower() != ".xlsx":
        parser.error("输出文件须使用 .xlsx 后缀")

    builder = Path(__file__).with_name("hook_handoff_workbook.mjs")
    with tempfile.TemporaryDirectory(dir=output.parent) as temporary:
        draft = Path(temporary) / output.name
        try:
            subprocess.run(["node", str(builder), str(args.spec), str(draft)], check=True)
            os.replace(draft, output)
        except (OSError, subprocess.CalledProcessError) as error:
            parser.exit(1, f"导出失败：{error}\n")
    print(output)


if __name__ == "__main__":
    main()

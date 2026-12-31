#!/usr/bin/env python3
"""big_gf2x:C++ NTL vs NTL.jl(C 后端关/开)三方对比表 + checksum 校验。

用法:python3 compare_big_gf2x.py results-big-gf2x-cpp.csv results-big-gf2x-julia.csv [输出.md]
"""
import csv
import sys
from pathlib import Path

if len(sys.argv) < 3:
    sys.exit(__doc__)

cpp_path, jl_path = sys.argv[1], sys.argv[2]
out_path = sys.argv[3] if len(sys.argv) > 3 else None


def load(path):
    with open(path, newline="") as f:
        return {row["workload"]: row for row in csv.DictReader(f)}


cpp, jl = load(cpp_path), load(jl_path)
sizes = [132, 512, 1024, 4096, 8192, 16384]

lines = [
    "# 大次数 GF2X 无进位乘:C++ NTL vs NTL.jl(C 后端关/开)",
    "",
    "> 操作数为确定性公式生成(两侧同一公式),checksum = splitmix64 按置位异或。",
    "> \"off\" = 纯 Julia(PCLMULQDQ llvmcall);\"on\" = set_c_backend!(true)(libgf2x Toom-Cook,≥512 bit 才路由)。",
    "",
    "| bits | C++ NTL (ms) | Julia off (ms) | Julia on (ms) | off/C++ | on/C++ | on vs off | checksum |",
    "|---:|---:|---:|---:|---:|---:|---:|:--:|",
]

ok = True
for bits in sizes:
    name = f"big_gf2x_mul_m{bits}"
    c = float(cpp[name]["ms"])
    off = float(jl[name + "_off"]["ms"])
    on = float(jl[name + "_on"]["ms"])
    ck_ok = cpp[name]["checksum"] == jl[name + "_off"]["checksum"] == jl[name + "_on"]["checksum"]
    ok = ok and ck_ok
    lines.append(
        f"| {bits} | {c:.4f} | {off:.4f} | {on:.4f} | {off/c:.2f}× | {on/c:.2f}× | {off/on:.2f}× | {'✓' if ck_ok else '✗'} |"
    )

lines.append("")
lines.append(
    "✓ 全部 checksum 一致(C++ NTL 与 NTL.jl 关/开三条路径计算结果逐位相同)。"
    if ok
    else "✗ 存在 checksum 不一致——结果有误,勿采信本表!"
)
report = "\n".join(lines)
print(report)
if out_path:
    Path(out_path).write_text(report + "\n")
    print(f"\n写入 {out_path}")
sys.exit(0 if ok else 1)
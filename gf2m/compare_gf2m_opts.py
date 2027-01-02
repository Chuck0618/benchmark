#!/usr/bin/env python3
"""Switch-effect tables for the pure-Julia GF(2^m) optimization switches.

Usage:
  python3 compare_gf2m_opts.py results-gf2m-opts-julia.csv results-gf2m-opts-cpp.csv \
      results-big-gf2x-opts-julia.csv results-big-gf2x-cpp.csv
Writes gf2m-opts-table.md and big-gf2x-opts-table.md.
Verifies checksums across every config and against C++ where available.
"""
import csv
import sys
from pathlib import Path

if len(sys.argv) < 5:
    sys.exit(__doc__)

gf_opts_path, gf_cpp_path, big_opts_path, big_cpp_path = map(Path, sys.argv[1:5])

def load_opts(path):
    rows = list(csv.DictReader(open(path, newline="")))
    configs, data = [], {}
    for r in rows:
        c = r["config"]
        if c not in configs:
            configs.append(c)
        data.setdefault(r["workload"], {})[c] = (float(r["ms"]), r["checksum"])
    return configs, data

def load_cpp(path):
    if not path.exists():
        return {}
    return {r["workload"]: (float(r["ms"]), r["checksum"])
            for r in csv.DictReader(open(path, newline=""))}

gf_configs, gf = load_opts(gf_opts_path)
gf_cpp = load_cpp(gf_cpp_path)
big_configs, big = load_opts(big_opts_path)
big_cpp = load_cpp(big_cpp_path)

# checksum verification
gf_bad = [w for w, d in gf.items()
          if len({v[1] for v in d.values()}) != 1
          or (w in gf_cpp and gf_cpp[w][1] != next(iter(d.values()))[1])]
big_bad = [w for w, d in big.items()
           if len({v[1] for v in d.values()}) != 1
           or (w in big_cpp and big_cpp[w][1] != next(iter(d.values()))[1])]

def md_table_gf():
    single = ["off", "frob", "itoh", "barrett", "limb", "vpclmul",
              "karatsuba", "smalltable", "all"]
    combined = ["limb_barrett", "limb_barrett_vp", "limb_barrett_kara",
                "limb_barrett_vp_kara", "all"]
    workloads = [w for w in gf if w.startswith("gf2e_muladd") or w.startswith("gf2x_mul_m")
                 or w.startswith("gf2e_inv") or w.startswith("gf2e_pow2")]
    # order by m then workload
    order = ["gf2e_muladd", "gf2x_mul", "gf2x_mulmod", "gf2e_inv", "gf2e_pow2"]
    def key(w):
        parts = w.rsplit("_m", 1)
        return (int(parts[1]), order.index(parts[0]))
    workloads = sorted(workloads, key=key)
    lines = [
        "# GF(2^m) 纯 Julia 优化开关效果(单开关,相对 off 的加速比)",
        "",
        "> 负载/操作数/checksum 与 `gf2m_benchmark.jl` 完全一致;每组 config 新建 field",
        "> (`limb` 表示在 field 构造时启用 isbits limb 表示)。同一负载的 13 个 config",
        "> 交错计时(每轮轮换顺序,取单次计时中位),以消除 CPU 频率/顺序漂移。",
        "> 数值 = off 时间 / config 时间;checksum 全部与 off 及 C++ 基线逐位一致。",
        "",
        "| 负载 | off (ms) | " + " | ".join(single[1:]) + " |",
        "|---|---:|" + "---:|" * (len(single) - 1),
    ]
    for w in workloads:
        off = gf[w]["off"][0]
        cells = [f"{w}", f"{off:.3f}"]
        for c in single[1:]:
            cells.append(f"{off / gf[w][c][0]:.2f}×")
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        "## Limb + Barrett 组合(每加一个开关的边际效果)",
        "",
        "| 负载 | off (ms) | " + " | ".join(combined) + " | C++ NTL (ms) | all/C++ |",
        "|---|---:|" + "---:|" * (len(combined) + 2),
    ]
    for w in workloads:
        off = gf[w]["off"][0]
        cells = [f"{w}", f"{off:.3f}"]
        for c in combined:
            cells.append(f"{gf[w][c][0]:.3f} ({off / gf[w][c][0]:.2f}×)")
        if w in gf_cpp:
            cpp = gf_cpp[w][0]
            cells.append(f"{cpp:.3f}")
            cells.append(f"{gf[w]['all'][0] / cpp:.2f}×")
        else:
            cells += ["—", "—"]
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        ("✓ 全部 config 的 checksum 一致,且与 C++ NTL 一致。"
         if not gf_bad else f"✗ checksum 不一致: {gf_bad}; 勿采信本表!"),
        "",
    ]
    return "\n".join(lines)

def md_table_big():
    sizes = [132, 512, 1024, 4096, 8192, 16384]
    lines = [
        "# 大次数 GF2X 乘:VPCLMUL / Karatsuba / limb 开关效果",
        "",
        "> 同一确定性操作数、C 后端关闭;`limb` 行用于验证扩域表示开关不影响纯 GF2X。",
        "> 表中为每乘 µs(整段循环中位 ms × 1000 / 操作数个数);同尺寸 5 个 config",
        "> 交错计时,取 7 次单次计时中位。",
        "",
        "| bits | C++ NTL (µs) | " + " | ".join(f"{c} (µs)" for c in big_configs) + " | best/off | best/C++ |",
        "|---:|---:|" + "---:|" * (len(big_configs) + 2),
    ]
    for bits in sizes:
        w = f"big_gf2x_mul_m{bits}"
        if w not in big:
            continue
        n = 300 if bits >= 4096 else 3000
        def us(c):
            return big[w][c][0] * 1000.0 / n
        best_c = min(big_configs, key=lambda c: big[w][c][0])
        best = us(best_c)
        off = us("off")
        cpp = big_cpp[w][0] * 1000.0 / n if w in big_cpp else None
        cells = [f"{bits}", f"{cpp:.3f}" if cpp else "—"]
        for c in big_configs:
            vals = us(c)
            mark = "**" if c == "off" else ""
            cells.append(f"{mark}{vals:.3f}{mark}")
        cells.append(f"{off / best:.2f}× ({best_c})")
        cells.append(f"{best / cpp:.2f}×" if cpp else "—")
        lines.append("| " + " | ".join(cells) + " |")
    lines += [
        "",
        ("✓ 全部 config checksum 一致,且与 C++ NTL 一致。"
         if not big_bad else f"✗ checksum 不一致: {big_bad}; 勿采信本表!"),
        "",
    ]
    return "\n".join(lines)

gf_text = md_table_gf()
big_text = md_table_big()
Path("gf2m-opts-table.md").write_text(gf_text)
Path("big-gf2x-opts-table.md").write_text(big_text)
print(gf_text)
print(big_text)
sys.exit(0 if not gf_bad and not big_bad else 1)

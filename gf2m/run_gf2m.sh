#!/usr/bin/env bash
# gf2m/run_gf2m.sh — GF(2^m) 扩域基准:NTL.jl vs C++ NTL(两方对比)
# 沿用本仓 workloads 的约定(measure 中位 ms、CSV、checksum 跨实现校验),但 GF(2^m)
# 是 Julia-vs-C++ 两方对比,独立于顶层 run.sh 的 baseline/optimized/cpp 三方框架。
#
# 用法:
#   NTL_JL=/path/to/ntl.jl bash run_gf2m.sh        # NTL_JL = 含 NTL.jl 的 Julia 项目目录
#   默认 NTL_JL=../../ntl.jl(本仓位于 GitDir/benchmark 时即 GitDir/ntl.jl)
# 依赖:g++、C++ NTL(含 gf2x,-lntl -lgf2x)、julia(NTL_JL 项目)
set -euo pipefail
cd "$(dirname "$0")"
NTL_JL=${NTL_JL:-../../ntl.jl}
export PATH="$HOME/.juliaup/bin:$PATH"

echo "=== 1. 编译 C++ 侧 ==="
g++ -O3 -march=native -o gf2m_benchmark_cpp gf2m_benchmark.cpp -lntl -lgf2x
echo "编译完成"

echo "=== 2. 跑 C++ NTL 基准 ==="
./gf2m_benchmark_cpp results-gf2m-cpp.csv

echo "=== 3. 跑 NTL.jl 基准(project=$NTL_JL)==="
julia --project="$NTL_JL" gf2m_benchmark.jl results-gf2m-julia.csv

echo "=== 4. 对比 + 生成报告 ==="
python3 compare_gf2m.py results-gf2m-cpp.csv results-gf2m-julia.csv gf2m-comparison-table.md
echo "完成。表格: gf2m-comparison-table.md"
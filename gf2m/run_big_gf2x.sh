#!/usr/bin/env bash
# run_big_gf2x.sh — 大次数 GF2X 无进位乘基准:C++ NTL vs NTL.jl(C 后端关/开)
#
# 用法:
#   NTL_JL=/path/to/ntl.jl bash run_big_gf2x.sh
#   默认 NTL_JL=../../ntl.jl(本仓位于 GitDir/benchmark 时即 GitDir/ntl.jl)
# 依赖:g++、C++ NTL(-lntl -lgf2x)、julia(NTL_JL 项目;libgf2x 用于 "on" 行)
set -euo pipefail
cd "$(dirname "$0")"
NTL_JL=${NTL_JL:-../../ntl.jl}
export PATH="$HOME/.juliaup/bin:$PATH"

echo "=== 1. 编译 C++ 侧 ==="
g++ -O3 -march=native -std=c++17 -o big_gf2x_mul_cpp big_gf2x_mul.cpp -lntl -lgf2x
echo "编译完成"

echo "=== 2. 跑 C++ NTL 基准 ==="
./big_gf2x_mul_cpp results-big-gf2x-cpp.csv

echo "=== 3. 跑 NTL.jl 基准(C 后端关/开)==="
julia --project="$NTL_JL" big_gf2x_mul.jl results-big-gf2x-julia.csv

echo "=== 4. 对比 + 生成报告 ==="
python3 compare_big_gf2x.py results-big-gf2x-cpp.csv results-big-gf2x-julia.csv big-gf2x-table.md
echo "完成。表格: big-gf2x-table.md"
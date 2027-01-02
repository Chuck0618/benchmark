#!/usr/bin/env bash
# run_gf2m_opts.sh — GF(2^m) 7 个纯 Julia 优化开关的效果基准
# 重跑同机 C++ NTL 基线 → 标准 gf2m 13 组 config → 大 GF2X 5 组 config → 出表
# 用法:NTL_JL=/path/to/ntl.jl bash run_gf2m_opts.sh
set -euo pipefail
cd "$(dirname "$0")"
NTL_JL=${NTL_JL:-../../ntl.jl}
export PATH="$HOME/.juliaup/bin:$PATH"

echo "=== 1. C++ NTL 基线(同机重跑) ==="
g++ -O3 -march=native -o gf2m_benchmark_cpp gf2m_benchmark.cpp -lntl -lgf2x
./gf2m_benchmark_cpp results-gf2m-opts-cpp.csv
g++ -O3 -march=native -std=c++17 -o big_gf2x_mul_cpp big_gf2x_mul.cpp -lntl -lgf2x
./big_gf2x_mul_cpp results-big-gf2x-opts-cpp.csv

echo "=== 2. 大次数 GF2X 开关扫描(5 configs,先跑短基准以免热降频) ==="
julia --project="$NTL_JL" big_gf2x_opts_benchmark.jl results-big-gf2x-opts-julia.csv

echo "=== 3. Julia GF(2^m) 开关扫描(13 configs) ==="
julia --project="$NTL_JL" gf2m_opts_benchmark.jl results-gf2m-opts-julia.csv

echo "=== 4. 校验 checksum 并生成表格 ==="
python3 compare_gf2m_opts.py \
  results-gf2m-opts-julia.csv results-gf2m-opts-cpp.csv \
  results-big-gf2x-opts-julia.csv results-big-gf2x-opts-cpp.csv
echo "完成:gf2m-opts-table.md, big-gf2x-opts-table.md"

# gf2m/ — GF(2^m) 二进制扩域基准(NTL.jl vs C++ NTL)

本目录补充顶层框架未覆盖的 **GF(2^m) 二进制扩域**(GF2E/GF2X)对比。顶层 `run.sh`/`workloads.*` 测的是素域(zz_p/ZZ_p)、多项式、LLL、NTT;GF(2^m) 扩域是 Hu–Ma R21 验算脚本的负载,此前是空白。

## 与顶层框架的关系

- **沿用相同约定**:`measure` 取中位 ms、CSV 列 `workload,package,backend,ms,checksum,trials,note`、checksum 跨实现校验。
- **独立两方对比**:GF(2^m) 是 Julia-vs-C++ 两方(无 baseline/optimized 三方),故独立成 `gf2m/` 子目录,不改动顶层 `compare.py` 的三方框架。

## 文件

| 文件 | 说明 |
|---|---|
| `gf2m_benchmark.cpp` | C++ 侧(NTL GF2E/GF2X),输出 CSV |
| `gf2m_benchmark.jl` | Julia 侧(NTL.jl),负载一一对应 |
| `compare_gf2m.py` | 联接 CSV、校验 checksum、算 Julia/C++ 比值、出表 |
| `run_gf2m.sh` | 一键:编译 C++ → 跑两侧 → 生成报告 |
| `gf2m-comparison-table.md` | 结果表(由 run_gf2m.sh 生成) |
| `results-gf2m-cpp.csv` / `results-gf2m-julia.csv` | 原始结果 |

## 运行

```bash
NTL_JL=/path/to/ntl.jl bash run_gf2m.sh   # NTL_JL = 含 NTL.jl 的 Julia 项目目录
```

依赖:g++、C++ NTL(含 gf2x,`-lntl -lgf2x`)、julia(NTL_JL 项目)。

## 设计要点

- **同一组硬编码不可约模多项式**(m=6/66/132;66/132 即 R21 验算的 h=1/h=2 扩域 F_{2^{66h}}),两侧用同一组 → 结果可逐位对比。
- **5 类负载 × 3 个 m = 15 项**:扩域乘加、GF2X 无进位乘、GF2X 模约化、求逆、Frobenius 幂。
- **checksum 跨实现校验**:结果元素按置位位置异或 `splitmix64(i)` 得 64 位哈希;两侧 15/15 一致 → 计算结果逐位相同。
- Julia 侧用**显式零参闭包**传 `record`(避免 do 块参数位置歧义)。
- `gf2e_muladd` 的 A 用**满次通用元**(而非生成元 x):避免 `c=c*A+B` 落入不动点导致计时低估。

## 结果摘要(NTL.jl 0.14.0 + 六轮优化 vs C++ NTL 11.6.0,m=132)

| 负载 | Julia/C++ |
|---|---|
| 扩域乘加(主负载) | ~6.1× |
| Frobenius 幂 x^{2^12} | ~4.5× |
| GF2X 无进位乘 | ~1.3× |
| GF2X 模约化 | ~1.9× |
| 扩域求逆 | ~62×(XGCD;Itoh–Tsujii 需每域预计算,未做) |

> **PCLMULQDQ 硬件乘(ntl.jl 第 8 轮)**:`_clmul64` 与 ModPoly{GF2} 乘改用 `Base.llvmcall` 调
> `llvm.x86.pclmulqdq` 内蕴函数(由 Julia 编译器编译,不链接外部库,仍是纯 Julia;非 x86 自动回退)。
> GF2X 无进位乘 3×→1.3×,扩域乘 2.4×,Frobenius 幂 7.5×→4.5×。扩域乘加的乘积约化(rem)占 MulMod ~63%,
> 经实测标量 `_divrem_buffers` 对 deg=132 已近最优(GF2X limb 路由/位掩码 packed 反而慢 3–5×,转换+扫描开销
> 在此次数下不划算),故 muladd 整体改善 ~11%。

详见 `gf2m-comparison-table.md` 与 ntl.jl 仓 `benchmark/gf2m-comparison.md`。
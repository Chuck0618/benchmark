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
| `big_gf2x_mul.cpp` / `big_gf2x_mul.jl` | 大次数 GF2X 乘基准:C++ NTL vs NTL.jl(C 后端关/开),132..16384 bit |
| `compare_big_gf2x.py` / `run_big_gf2x.sh` | 大次数基准的对比与一键运行 |
| `big-gf2x-table.md` / `results-big-gf2x-*.csv` | 大次数基准结果 |
| `gf2m_opts_benchmark.jl` | 7 个纯 Julia 优化开关的效果基准(13 config 交错计时) |
| `big_gf2x_opts_benchmark.jl` | 大次数 GF2X 的 VPCLMUL/Karatsuba/limb 开关扫描(5 config) |
| `compare_gf2m_opts.py` / `run_gf2m_opts.sh` | 开关基准的对比与一键运行 |
| `gf2m-opts-table.md` / `big-gf2x-opts-table.md` | 开关基准结果表 |
| `results-gf2m-opts-*.csv` / `results-big-gf2x-opts-*.csv` | 开关基准原始结果 |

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

## 大次数 GF2X 乘基准(big_gf2x)与可选 C 后端

ntl.jl 新增**可选 C 后端开关** `set_c_backend!(true)`:≥512 bit 的 GF(2) 无进位乘经 ccall 路由到
**libgf2x**(纯 C 库,Toom-Cook;默认关=纯 Julia,库缺失静默回退,结果逐位一致)。本目录标准基准
(m≤132)低于阈值、恒走 Julia 路径,故 `run_gf2m.sh` 的数字与该开关无关;`run_big_gf2x.sh` 覆盖
C 后端起作用的 1024..16384 bit 区间,做 **C++ NTL vs Julia(关)vs Julia(开)** 三方对比:

```bash
NTL_JL=/path/to/ntl.jl bash run_big_gf2x.sh   # 依赖 libgf2x("on" 行)
```

结果摘要(µs/次乘,checksum 三路径一致):

| bits | C++ NTL | Julia 关 | Julia 开 | 关/C++ | 开/C++ |
|---:|---:|---:|---:|---:|---:|
| 132 | 0.085 | 0.145 | 0.139 | 1.71× | 1.65× |
| 1024 | 0.766 | 1.600 | 0.919 | 2.09× | 1.20× |
| 4096 | 6.78 | 31.27 | 14.50 | 4.61× | 2.14× |
| 16384 | 56.35 | 440.90 | 118.43 | 7.82× | **2.10×** |

要点:① 阈值路由(≥512 bit)保证开关**永不亏**——实测交叉点以下 libgf2x 通用分派反而慢(132bit 慢 1.29×);
② 开启后大次数与 C++ 差距从 1.7–7.8× 缩到 1.2–2.1×(残差 = BigInt↔limb 转换 + ccall 开销 + Julia 对象模型);
③ libntl 是 C++ 库(符号修饰/模板/全局 `GF2E::init` 上下文)不可 ccall,故选纯 C 的 libgf2x;
本机构建(3.0.0)仅导出 `gf2x_mul` 族,故 C 后端只覆盖乘法。详见 ntl.jl 仓 README "Optional C backend"。

详见 `gf2m-comparison-table.md`、`big-gf2x-table.md` 与 ntl.jl 仓 `benchmark/gf2m-comparison.md`。

## 7 个纯 Julia 优化开关的效果基准(*_opts)

ntl.jl 新增 7 个**默认关**的纯 Julia 加速开关(`FROBENIUS_SQUARING` / `ITOH_TSUJII_INV` /
`BARRETT_REDUCTION` / `LIMB_EXTENSION_REP` / `VPCLMUL` / `KARATSUBA_CLMUL` / `SMALL_FIELD_TABLES`,
详见 ntl.jl 仓 README "Optional pure-Julia finite-field acceleration switches")。本目录用
`run_gf2m_opts.sh` 量化每个开关的收益:

```bash
NTL_JL=/path/to/ntl.jl bash run_gf2m_opts.sh
```

- **交错计时**:同一负载的 13 个 config(off + 7 单开关 + limb/barrett 组合 + all)在每轮**轮换顺序**
  交错计时、取单次中位,以消除 CPU 频率/顺序漂移(否则先跑的 config 会因频率爬升显得虚快)。
- **checksum 全一致**:所有 config 与 off 及 C++ 基线逐位一致。
- **建表成本不计入**:Frobenius/Barrett/Itoh–Tsujii 结构在首次使用且越过阈值(64 次平方 / 8 次求逆)后
  惰性构建,小域表首次使用即构建;基准数字**不含**这一一次性成本。

结果摘要(相对 off 的加速比;完整表见 `gf2m-opts-table.md`、`big-gf2x-opts-table.md`):

| 负载 | 最佳单开关 | all | all/C++ |
|---|---|---|---|
| GF(2⁶) 乘加 | limb 2.34× | 5.59× | 0.40× |
| GF(2⁶) 求逆 | small-tables 283× | 749× | 0.11× |
| GF(2⁶⁶) 乘加 | barrett 4.89× | 10.72× | 0.45× |
| GF(2⁶⁶) 求逆 | itoh–tsujii 5.71× | 28.35× | 1.74× |
| GF(2¹³²) 乘加 | barrett 5.99× | 32.54× | 0.18× |
| GF(2¹³²) 求逆 | itoh–tsujii 4.86× | 41.27× | 1.37× |
| GF(2¹³²) Frobenius 幂 | frobenius 3.52× | 8.52× | 0.50× |

诚实的负面/边界结果:① `VPCLMUL`/`KARATSUBA_CLMUL` 针对 3-limb(≥129 bit)操作数,在小 GF2X(6/66 bit)
上反而慢 0.82–0.91×;② `BARRETT_REDUCTION` 单独开启会让 GF(2⁶) 的 `pow2` 慢 0.64×(小 m 下平方-乘路径
的表示转换开销),需配合 limb 表示或 m ≥ 66 才稳赚;③ m=66/132 求逆虽相对 off 大幅加速,仍比 C++ NTL 慢
~1.4–1.7×。大次数 GF2X(≥132 bit)上 `VPCLMUL`/`Karatsuba` 相对 off 提速 1.46–1.87×,132–1024 bit 已接近
C++(1.02–1.09×),4096–16384 bit 仍落后 2.6–4.5×(该区间建议用 C 后端)。
// big_gf2x_mul.cpp — 大次数 GF2X 无进位乘:C++ NTL 侧
//
// 目的:NTL.jl 的可选 C 后端(set_c_backend!)在 ≥512 bit 才路由到 libgf2x,
// 标准 gf2m 基准(m≤132)覆盖不到该区间。本基准在 132..16384 bit 上做
// C++ NTL vs NTL.jl(C 后端关/开)三方对比。
//
// 操作数用确定性公式生成(bit i = f(i),两侧同一公式,无 RNG 依赖)
// → 结果可跨实现做 checksum 校验(splitmix64 按置位异或,与 gf2m_benchmark 同款)。
#include <NTL/GF2X.h>
#include <NTL/version.h>
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <fstream>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string>
#include <vector>
using namespace NTL;
using namespace std;

// ---- splitmix64(与 Julia 侧逐位一致)----
static uint64_t splitmix64(uint64_t z) {
    z += 0x9E3779B97F4A7C15ULL;
    z = (z ^ (z >> 30)) * 0xBF58476D1CE4E5B9ULL;
    z = (z ^ (z >> 27)) * 0x94D049BB133111EBULL;
    return z ^ (z >> 31);
}
// checksum:对置位位置 i 异或 splitmix64(i),输出 16 位 hex(两侧一致)
static string gf2x_hash_hex(const GF2X& f) {
    uint64_t h = 0;
    long n = NumBits(f);
    for (long i = 0; i < n; ++i)
        if (IsOne(coeff(f, i))) h ^= splitmix64((uint64_t)i);
    ostringstream out;
    out << hex << setfill('0') << setw(16) << h;
    return out.str();
}

// ---- 确定性位生成(与 Julia 侧 big_gf2x_mul.jl 同一公式)----
static bool bit_a(uint64_t i) { return (i * 2654435761ULL % 97ULL) % 2ULL == 0ULL; }
static bool bit_b(uint64_t i) { return (i * 40503ULL % 89ULL) % 2ULL == 1ULL; }

int main(int argc, char** argv) {
    string out = argc > 1 ? argv[1] : "results-big-gf2x-cpp.csv";
    ofstream f(out);
    f << "workload,package,backend,ms,checksum,trials,note\n";
    vector<long> sizes = {132, 512, 1024, 4096, 8192, 16384};
    for (long bits : sizes) {
        GF2X a, b;
        for (long i = 0; i < bits; i++) {
            if (bit_a((uint64_t)i)) SetCoeff(a, i);
            if (bit_b((uint64_t)i)) SetCoeff(b, i);
        }
        long n = bits >= 4096 ? 300 : 3000;
        vector<double> times;
        GF2X acc;
        for (int r = 0; r < 5; r++) {
            auto t0 = chrono::steady_clock::now();
            for (long i = 0; i < n; i++) acc = a * b;
            auto t1 = chrono::steady_clock::now();
            // 与 Julia 侧及 gf2m 基准同约定:ms = 每 rep(n 次乘)总耗时,取 5 rep 中位
            times.push_back(chrono::duration<double, milli>(t1 - t0).count());
        }
        sort(times.begin(), times.end());
        double ms = times[times.size() / 2];
        string name = "big_gf2x_mul_m" + to_string(bits);
        string ck = gf2x_hash_hex(acc);
        f << name << ",C++ NTL,GF2X," << fixed << setprecision(8) << ms << ',' << ck << ',' << n
          << ",carry-less mul " << bits << " bits; ms=rep total (" << n << " muls); median of 5\n";
        cout << name << " " << ms << " ms  ck=" << ck << "\n";
    }
    f.close();
    cout << "NTL version " << NTL_VERSION << "; wrote " << out << "\n";
    return 0;
}
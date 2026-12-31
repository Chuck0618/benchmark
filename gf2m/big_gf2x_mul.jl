# big_gf2x_mul.jl — 大次数 GF2X 无进位乘:NTL.jl 侧(C 后端关/开各一行)
#
# 与 big_gf2x_mul.cpp 同一确定性操作数公式 → checksum 跨实现可校验。
# "off" 行 = 纯 Julia(PCLMULQDQ llvmcall);"on" 行 = set_c_backend!(true)(libgf2x Toom-Cook)。
# 运行:julia --project=$NTL_JL big_gf2x_mul.jl results-big-gf2x-julia.csv

using NTL
using NTL: GF2X, set_c_backend!
using Statistics

function splitmix64(z::UInt64)::UInt64
    z += 0x9E3779B97F4A7C15
    z = (z ⊻ (z >> 30)) * 0xBF58476D1CE4E5B9
    z = (z ⊻ (z >> 27)) * 0x94D049BB133111EB
    return z ⊻ (z >> 31)
end

function hash_hex_from_bits(b::BigInt)::String
    h = UInt64(0)
    while b != 0
        l = trailing_zeros(b)
        h ⊻= splitmix64(UInt64(l))
        b &= b - 1
    end
    return lpad(string(h; base=16), 16, '0')
end

# ---- 确定性位生成(与 C++ 侧同一公式;i ≤ 16383,UInt64 乘法无溢出)----
bit_a(i::Int) = (UInt64(i) * 2654435761 % 97) % 2 == 0
bit_b(i::Int) = (UInt64(i) * 40503 % 89) % 2 == 1

function build(bits::Int)
    a = BigInt(0); b = BigInt(0)
    for i in 0:bits-1
        bit_a(i) && (a |= BigInt(1) << i)
        bit_b(i) && (b |= BigInt(1) << i)
    end
    return GF2X(a), GF2X(b)
end

function record(io, name, backend, note, reps, fn)
    checksum = fn()  # 预热/JIT 排除
    times = Vector{Float64}(undef, reps)
    for i in 1:reps
        times[i] = @elapsed (checksum = fn())
    end
    ms = 1000 * median(times)
    println(name, " ", ms, " ms")
    println(io, join((name, "NTL.jl", backend, ms, checksum, reps, note), ','))
    flush(io)
end

function main()
    output = length(ARGS) >= 1 ? ARGS[1] : "results-big-gf2x-julia.csv"
    open(output, "w") do io
        println(io, "workload,package,backend,ms,checksum,trials,note")
        if !NTL._HAS_LIBGF2X
            error("libgf2x 不可用——\"on\" 行无意义。请安装 libgf2x(如 apt install libgf2x-dev)后重跑。")
        end
        for bits in (132, 512, 1024, 4096, 8192, 16384)
            f, g = build(bits)
            n = bits >= 4096 ? 300 : 3000
            note = "carry-less mul $bits bits; ms=rep total ($n muls); median of 5"
            # 关(纯 Julia:PCLMULQDQ llvmcall 路径)
            set_c_backend!(false)
            record(io, "big_gf2x_mul_m$(bits)_off", "GF2X", note * "; C backend off", 5, () -> begin
                c = f
                for _ in 1:n; c = f * g; end
                hash_hex_from_bits(NTL.bits(c))
            end)
            # 开(libgf2x Toom-Cook;≥512 bit 才实际路由,小次数自动留 Julia 路径)
            set_c_backend!(true)
            record(io, "big_gf2x_mul_m$(bits)_on", "GF2X", note * "; C backend on", 5, () -> begin
                c = f
                for _ in 1:n; c = f * g; end
                hash_hex_from_bits(NTL.bits(c))
            end)
        end
        set_c_backend!(false)  # 恢复默认
    end
    println("Wrote ", output)
end

main()
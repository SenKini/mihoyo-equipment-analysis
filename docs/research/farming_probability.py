# -*- coding: utf-8 -*-
"""
装备刷取概率：精确枚举 vs 蒙特卡洛
----------------------------------
演示三件事：
1. 单件圣遗物的「有效词条数」分布可以精确算出来（组合枚举 + 多项式分布），
   不需要抽样，毫秒级、零方差。
2. 朴素蒙特卡洛在同一问题上，尾部概率的相对误差随 1/sqrt(N) 收敛，
   算"稀有事件"（毕业件）时极不划算。
3. 由精确分布直接得到刷取命中率与 N50，用于排序"先刷哪个部位"。

数据口径：原神 5★ 圣遗物，副词条池与权重见 docs/概率数据表.md。
"""
import math, time
from collections import defaultdict
import numpy as np

# ---------------- 配置 ----------------
POOL = {"atk_flat": 150, "def_flat": 150, "hp_pct": 100, "atk_pct": 100,
        "def_pct": 100, "em": 100, "er": 100, "cr": 75, "cd": 75}  # 生之花：不含主词条 hp_flat
# 角色权重，放大 10 倍存成整数，保证 W 是整数（单位：0.1 词条）
WEIGHT = {"cr": 10, "cd": 10, "hp_pct": 9, "em": 5, "atk_pct": 3, "er": 2}
for _k in POOL:
    WEIGHT.setdefault(_k, 0)

P_4SUB = 0.2          # 初始 4 条副词条的概率（3 条 : 4 条 = 4 : 1）
N_UPG_4SUB = 5        # 4 条起手：5 次强化全部叠加
N_UPG_3SUB = 4        # 3 条起手：+4 级先补第 4 条，剩 4 次叠加

def compositions(n, k):
    """n 个相同球放进 k 个格子的全部组合"""
    if k == 1:
        yield (n,); return
    for i in range(n + 1):
        for rest in compositions(n - i, k - 1):
            yield (i,) + rest

def multinom_pmf(x, n):
    return math.factorial(n) / (math.prod(math.factorial(v) for v in x) * 4 ** n)

def weighted_sets(pool, k):
    """不放回加权抽取 k 个不同词条，返回 {排序后的元组: 概率}"""
    items = sorted(pool)
    out = defaultdict(float)
    def rec(chosen, remaining, p):
        if len(chosen) == k:
            out[tuple(sorted(chosen))] += p; return
        total = sum(pool[s] for s in remaining)
        for s in remaining:
            rec(chosen + [s], [x for x in remaining if x != s], p * pool[s] / total)
    rec([], items, 1.0)
    return out

def upgrade_pmf(stats, n_upg):
    """4 条词条 + n_upg 次强化（每次等概率落在 4 条之一）后的 W 分布"""
    dist = defaultdict(float)
    for x in compositions(n_upg, 4):
        p = multinom_pmf(x, n_upg)
        w = sum(WEIGHT[s] * (1 + xi) for s, xi in zip(stats, x))
        dist[w] += p
    return dist

def exact_distribution(pool=POOL, weight=WEIGHT):
    """单件圣遗物的 W（有效词条数 ×10）精确分布"""
    global WEIGHT
    WEIGHT = weight
    dist = defaultdict(float)
    sel4 = weighted_sets(pool, 4)
    sel3 = weighted_sets(pool, 3)
    for stats, p in sel4.items():                       # 4 条起手
        for w, pw in upgrade_pmf(stats, N_UPG_4SUB).items():
            dist[w] += P_4SUB * p * pw
    for stats, p in sel3.items():                       # 3 条起手：第 4 条在 +4 级补充
        rest = [s for s in pool if s not in stats]
        total = sum(pool[s] for s in rest)
        for s4 in rest:
            for w, pw in upgrade_pmf(stats + (s4,), N_UPG_3SUB).items():
                dist[w] += (1 - P_4SUB) * p * (pool[s4] / total) * pw
    s = sum(dist.values())
    return {w: v / s for w, v in dist.items()}

def mc_distribution(n, seed=0, pool=POOL, weight=WEIGHT):
    """向量化蒙特卡洛：直接抽样到"哪条词条、被叠加几次" """
    rng = np.random.default_rng(seed)
    stats = list(pool)
    pw = np.array([pool[s] for s in stats], float)
    wv = np.array([weight.get(s, 0) for s in stats], float)
    n4 = rng.random(n) < P_4SUB
    counts = np.zeros((n, 4))
    for i in range(n):
        k = 4 if n4[i] else 3
        w = pw.copy()
        chosen = []
        for _ in range(k):
            j = rng.choice(len(stats), p=w / w.sum())
            chosen.insert(rng.integers(len(chosen) + 1), j); w[j] = 0.0
        if k == 3:  # +4 级补第 4 条
            j = rng.choice(len(stats), p=w / w.sum())
            chosen.append(j)
        base = np.array(chosen)
        upg = N_UPG_4SUB if k == 4 else N_UPG_3SUB
        # 5（或 4）次强化：按多项式分布分到 4 条上
        alloc = rng.multinomial(upg, [0.25] * 4)
        counts[i] = alloc
        _ = base
    return counts  # 见下方 vectorized_score，此处保留结构以便阅读

def mc_tail(n, thresholds, seed=0, chunk=200_000):
    """分批生成，统计 P(W>=t)，返回 {t: (p_hat, se, n)}"""
    rng = np.random.default_rng(seed)
    stats = list(POOL)
    pw = np.array([POOL[s] for s in stats], float)
    wv = np.array([WEIGHT.get(s, 0) for s in stats], float)
    hits = {t: 0 for t in thresholds}
    done = 0
    while done < n:
        m = min(chunk, n - done)
        sub = rng.random((m,))
        # 每条样本一次性决定：起手条数、选了哪 4 条、强化分配
        for i in range(m):
            k = 4 if sub[i] < P_4SUB else 3
            w = pw.copy(); chosen = []
            for _ in range(k):
                j = rng.choice(len(stats), p=w / w.sum())
                chosen.append(j); w[j] = 0.0
            if k == 3:
                j = rng.choice(len(stats), p=w / w.sum()); chosen.append(j)
            alloc = rng.multinomial(N_UPG_4SUB if k == 4 else N_UPG_3SUB, [0.25] * 4)
            W = float((wv[chosen] * (1 + alloc)).sum())
            for t in thresholds:
                if W >= t:
                    hits[t] += 1
        done += m
    return {t: hits[t] / n for t in thresholds}

if __name__ == "__main__":
    import sys
    out = []
    P = print

    def print(*a, **k):  # 同时写文件，避免控制台编码问题
        s = " ".join(str(x) for x in a)
        out.append(s); P(s, **k)

    t0 = time.perf_counter(); ex = exact_distribution(); t_ex = time.perf_counter() - t0
    print(f"[exact] {t_ex*1000:.1f} ms, states={len(ex)}")
    print("\n阈值(词条)  P_exact")
    for t in (30, 40, 50, 60, 70):
        print(f"{t/10:>8.1f}  {sum(p for w,p in ex.items() if w>=t):>10.6f}")
    print(f"E[rolls] = {sum(w*p for w,p in ex.items())/10:.3f}")

    print("\n[MC convergence] threshold=7.0 rolls, exact p=%.6f" % sum(p for w,p in ex.items() if w>=70))
    print(f"{'N':>9} {'p_hat':>10} {'rel.err':>8} {'SE':>9} {'hits':>7}")
    p_true = sum(p for w,p in ex.items() if w>=70)
    for n in (10_000, 100_000, 1_000_000):
        t0 = time.perf_counter(); p_hat = mc_tail(n, [70], seed=7)[70]; dt = time.perf_counter()-t0
        se = math.sqrt(p_hat*(1-p_hat)/n)
        print(f"{n:>9} {p_hat:>10.6f} {abs(p_hat-p_true)/p_true:>7.1%} {se:>9.6f} {p_hat*n:>7.0f}  ({dt:.1f}s)")

    print("\n[farm plan] 生之花（主词条固定），p_set=0.5, p_slot=0.2, 每轮 1 件")
    print(f"{'当前词条':>8} {'P(提升)':>9} {'每轮命中':>9} {'N50(次)':>8} {'体力(20/次)':>10}")
    for cur in (30, 40, 50, 60):
        p_up = sum(p for w, p in ex.items() if w > cur)
        p_run = 0.5 * 0.2 * p_up
        n50 = math.log(0.5) / math.log(1 - p_run) if 0 < p_run < 1 else float("inf")
        print(f"{cur/10:>8.1f} {p_up:>9.4f} {p_run:>9.5f} {n50:>8.1f} {n50*20:>10.0f}")


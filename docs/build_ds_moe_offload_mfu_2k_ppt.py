#!/usr/bin/env python3
"""Huawei-style deck: same offload and MFU analysis with a 2048-card supernode."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ds-moe-offload-mfu-2k.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK, RED, NAVY = "181C23", "C7000B", "344659"
WHITE, MUTED = "FFFFFF", "5C6570"
ZEBRA, TEAL, TEAL_BG = "F4F6F8", "0E7A76", "E7F4F3"
GOLD, GOLD_BG = "7A541C", "F8F1E4"
BLUE_BG = "E8EEF5"

S = 8 * 1024 * 1024
CP, DP, EP = 4096, 256, 512
SN = 2048
CARDS = CP * DP
L, N_CSA, N_HCA = 61, 30, 31
H, HEADS, HD = 12288, 192, 512
Q_LORA, O_GROUPS, O_LORA = 2688, 16, 1792
IDX_H, IDX_D, TOPK_IDX, WIN = 64, 128, 1024, 128
E, TOPK, INTER, VOCAB = 4096, 74, 4352, 129280
HC = 4
IMB = 1.3
PEAK = 3.6e15
VEC = 180e12
HBM = 384e9
HBM_BW = 38.4e12
BW_D2D_RAW = 3600e9
BW_PARAM_RAW = 200e9
BW_IN = BW_D2D_RAW * 0.70
BW_OUT = BW_PARAM_RAW * 0.70
ETA_GEMM, ETA_CSA, ETA_HCA = 0.80, 0.5491, 0.7139
B = 2
T = S // CP
EXP = E // EP
RT_BAL = T * TOPK
RT = int(RT_BAL * IMB)


def gb(x):
    return x / 1e9


def gemm(n, i, o):
    return 2 * n * i * o


def gemm_bytes(tokens, inn, out):
    return (tokens * inn + inn * out + tokens * out) * B


def avail(comm):
    return max(HBM_BW - comm, 1.0)


def bound(flops, eta, nbytes, comm=0.0):
    return max(flops / (PEAK * eta), nbytes / avail(comm))


def attn_params(kind):
    p = H * Q_LORA + Q_LORA + Q_LORA * HEADS * HD + H * HD + HD
    p += HEADS * HD * O_LORA + O_GROUPS * O_LORA * H
    coff = 2 if kind == "csa" else 1
    ratio = 4 if kind == "csa" else 128
    p += 2 * H * coff * HD + ratio * coff * HD
    if kind == "csa":
        p += Q_LORA * IDX_H * IDX_D + H * IDX_H + 2 * H * 2 * IDX_D + 4 * 2 * IDX_D
    return p


P_CSA, P_HCA = attn_params("csa"), attn_params("hca")
P_ATTN = N_CSA * P_CSA + N_HCA * P_HCA
P_ROUTER = L * H * E
P_SHARED = L * 3 * H * INTER
P_EMBED = 2 * VOCAB * H
P_EXP = L * EXP * 3 * H * INTER
P_LOCAL = P_ATTN + P_ROUTER + P_SHARED + P_EMBED + P_EXP
P_TOTAL = P_ATTN + P_ROUTER + P_SHARED + P_EMBED + L * E * 3 * H * INTER
P_EMB = VOCAB * H
P_DENSE = P_ATTN + P_ROUTER + P_SHARED + P_EMBED
# Mixed-precision Adam shard: FP16 weight, FP32 grad, FP32 master, FP32 momentum, FP32 variance.
STATE_BYTES = 18
STATE = (P_LOCAL / DP) * STATE_BYTES
RESERVE = 24e9
ROOM = HBM - STATE - RESERVE

FWD_Q = gemm(T, H, Q_LORA) + gemm(T, Q_LORA, HEADS * HD)
FWD_WKV = gemm(T, H, HD)
FWD_O = gemm(T, HEADS * HD, O_LORA) + gemm(T, O_GROUPS * O_LORA, H)
FWD_IDX_PROJ = gemm(T, Q_LORA, IDX_H * IDX_D) + gemm(T, H, IDX_H) + 2 * gemm(T, H, 2 * IDX_D)
ATTN_CSA = FWD_Q + FWD_WKV + FWD_O + 2 * gemm(T, H, 2 * HD) + FWD_IDX_PROJ
ATTN_HCA = FWD_Q + FWD_WKV + FWD_O + 2 * gemm(T, H, HD)


def visible(rank):
    base = rank * T
    idx = hca = csa = 0
    for j in range(T):
        seen = base + j + 1
        idx_vis = min(S // 4, seen // 4)
        hca_vis = min(S // 128, seen // 128)
        idx += idx_vis
        hca += hca_vis
        csa += min(TOPK_IDX, idx_vis) + WIN
    return idx / T, hca / T + WIN, csa / T


def rank_ops(rank, rt):
    idx, hca, csa = visible(rank)
    fl_idx = 2 * T * idx * IDX_H * IDX_D
    fl_csa = 4 * T * csa * HEADS * HD
    fl_hca = 4 * T * hca * HEADS * HD
    bytes_csa_gemm = (
        gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
        + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
        + 2 * gemm_bytes(T, H, 2 * HD) + gemm_bytes(T, Q_LORA, IDX_H * IDX_D)
        + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D)
    )
    bytes_hca_gemm = (
        gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
        + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
        + 2 * gemm_bytes(T, H, HD)
    )
    bytes_idx = (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * idx) * B
    bytes_csa = (T * HEADS * HD + T * csa * HD * 2 + T * HEADS * HD) * B
    bytes_hca = (T * HEADS * HD + hca * HD * 2 + T * HEADS * HD) * B
    moe = gemm(T, H, E) + 6 * T * H * INTER + 6 * rt * H * INTER
    bytes_moe = gemm_bytes(T, H, E) + 3 * gemm_bytes(T, H, INTER) + 3 * gemm_bytes(rt, H, INTER) + rt * INTER * 3 * B
    t_csa = bound(ATTN_CSA, ETA_GEMM, bytes_csa_gemm, BW_OUT) + bound(fl_idx + fl_csa, ETA_CSA, bytes_idx + bytes_csa, BW_OUT)
    t_hca = bound(ATTN_HCA, ETA_GEMM, bytes_hca_gemm, BW_OUT) + bound(fl_hca, ETA_HCA, bytes_hca, BW_OUT)
    t_moe = bound(moe, ETA_GEMM, bytes_moe, BW_IN)
    t_elem = (2 * T * H * 2 * B) / avail(BW_OUT)
    fwd = (
        N_CSA * (t_csa + t_moe + t_elem)
        + N_HCA * (t_hca + t_moe + t_elem)
        + bound(gemm(T, H, VOCAB), ETA_GEMM, gemm_bytes(T, H, VOCAB), BW_OUT)
    )
    flops = N_CSA * (ATTN_CSA + fl_idx + fl_csa + moe) + N_HCA * (ATTN_HCA + fl_hca + moe) + gemm(T, H, VOCAB)
    return {
        "t_csa": t_csa, "t_hca": t_hca, "t_moe": t_moe, "fwd": fwd, "flops": flops,
        "fl_idx": fl_idx, "fl_csa": fl_csa, "fl_hca": fl_hca, "idx": idx, "hca": hca, "csa": csa,
    }


FWD_USEFUL = sum(rank_ops(r, RT_BAL)["flops"] for r in range(CP)) / CP
MODEL = 3 * FWD_USEFUL
EARLY = rank_ops(0, RT_BAL)
LAST = rank_ops(CP - 1, RT)
FWD_COMPUTE = LAST["fwd"]
BWD_COMPUTE = 2 * FWD_COMPUTE
FWD_TIME = FWD_COMPUTE
BWD_TIME = BWD_COMPUTE

T_QUP = L * bound(gemm(T, Q_LORA, HEADS * HD), ETA_GEMM, gemm_bytes(T, Q_LORA, HEADS * HD), BW_OUT)
T_IDX = N_CSA * (
    bound(FWD_IDX_PROJ, ETA_GEMM, gemm_bytes(T, Q_LORA, IDX_H * IDX_D) + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D), BW_OUT)
    + bound(LAST["fl_idx"], ETA_CSA, (T * IDX_H * IDX_D + (S // 4) * IDX_D + T * LAST["idx"]) * B, BW_OUT)
)
T_O = L * bound(FWD_O, ETA_GEMM, gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H), BW_OUT)
T_MOE = L * bound(6 * T * H * INTER + 6 * RT * H * INTER, ETA_GEMM, 3 * gemm_bytes(T, H, INTER) + 3 * gemm_bytes(RT, H, INTER) + RT * INTER * 3 * B, BW_IN)
T_HCA = N_HCA * bound(LAST["fl_hca"], ETA_HCA, (T * HEADS * HD + LAST["hca"] * HD * 2 + T * HEADS * HD) * B, BW_OUT)
T_CSA = N_CSA * bound(LAST["fl_csa"], ETA_CSA, (T * HEADS * HD + T * LAST["csa"] * HD * 2 + T * HEADS * HD) * B, BW_OUT)
T_RMS = L * ((2 * T * H * B) / avail(BW_OUT))
TIME_SEL = T_RMS + T_QUP + T_IDX + T_O + T_MOE
TIME_FULL = FWD_COMPUTE

AG_BYTES = 2
RS_BYTES = 4
GATHER_ATTN = (P_ATTN / L) * AG_BYTES
GATHER_EXP = EXP * 3 * H * INTER * AG_BYTES
GATHER_SHARE = (3 * H * INTER + H * E) * AG_BYTES
GATHER = GATHER_ATTN + GATHER_EXP + GATHER_SHARE
GATHER_CSA = (P_CSA + EXP * 3 * H * INTER + 3 * H * INTER + H * E) * AG_BYTES
GATHER_HCA = (P_HCA + EXP * 3 * H * INTER + 3 * H * INTER + H * E) * AG_BYTES
AG_EMB = P_EMB * AG_BYTES
RS_LAYER = GATHER / AG_BYTES * RS_BYTES
RS_EMB = P_EMB * RS_BYTES
RS = P_LOCAL * RS_BYTES
AG_FWD = AG_EMB + L * GATHER + AG_EMB
AG_BWD = AG_EMB + L * GATHER + AG_EMB
T_EMBED_FWD = bound(gemm(T, H, VOCAB), ETA_GEMM, gemm_bytes(T, H, VOCAB), BW_OUT)
T_EMBED_BWD = 2 * T_EMBED_FWD
T_ELEM = (2 * T * H * 2 * B) / avail(BW_OUT)
# Two FSDP units per layer: attention weights, then MoE weights
# (router, shared expert, and the local routed experts).
AG_ATTN_CSA = P_CSA * AG_BYTES
AG_ATTN_HCA = P_HCA * AG_BYTES
AG_MOE = GATHER_EXP + GATHER_SHARE
RS_ATTN_CSA = P_CSA * RS_BYTES
RS_ATTN_HCA = P_HCA * RS_BYTES
RS_MOE = (EXP * 3 * H * INTER + 3 * H * INTER + H * E) * RS_BYTES
RS_SHARE = (3 * H * INTER + H * E) * RS_BYTES
LAST_ATTN_CSA = LAST["t_csa"] + T_ELEM
LAST_ATTN_HCA = LAST["t_hca"] + T_ELEM
LAST_MOE = LAST["t_moe"]
EARLY_ATTN_CSA = EARLY["t_csa"] + T_ELEM
EARLY_ATTN_HCA = EARLY["t_hca"] + T_ELEM
EARLY_MOE = EARLY["t_moe"]
EXP_REP = CP // EP
EXP_PER_SN = SN // EP
SN_PER_CP = CP // SN
EXP_GRAD = EXP * 3 * H * INTER * RS_BYTES
if EXP_PER_SN == 1:
    EXP_AR_LAYER = 2 * (EXP_REP - 1) / EXP_REP * EXP_GRAD / BW_OUT
else:
    EXP_AR_LAYER = (
        2 * (EXP_PER_SN - 1) / EXP_PER_SN * EXP_GRAD / BW_IN
        + 2 * ((SN_PER_CP - 1) / SN_PER_CP) * EXP_GRAD / BW_OUT
    )
def hier_dense_rs(grad_bytes, bw_d2d, bw_param):
    # Same dense weights sit on every card of the replica. One supernode holds SN of them.
    intra = grad_bytes / bw_d2d
    inter_replica = (grad_bytes / SN) * 2 * ((SN_PER_CP - 1) / SN_PER_CP) / bw_param
    inter_dp = (grad_bytes / SN) * (DP - 1) / DP / bw_param
    return intra + inter_replica + inter_dp


def hier_expert_rs(bw_param):
    # Holders have already reduced the expert gradient. DP peers are in different supernodes.
    return EXP_GRAD * (DP - 1) / DP / bw_param


def hier_scale_out_bytes(ag_bytes, holders_in_sn):
    # Per-card parameter-plane bytes: remote shards fetched once per holder group.
    return ag_bytes * (DP - 1) / DP / holders_in_sn


def hier_ag(ag_bytes, holders_in_sn, bw_d2d, bw_param):
    # Cards in one supernode hold the same FSDP shard. Remote shards cross the parameter plane
    # once per holder group, then the full weights broadcast inside the supernode on D2D.
    scale_out = hier_scale_out_bytes(ag_bytes, holders_in_sn) / bw_param
    scale_up = ag_bytes / bw_d2d
    return scale_out + scale_up


def moe_ag_scale_out_bytes():
    return hier_scale_out_bytes(GATHER_EXP, EXP_PER_SN) + hier_scale_out_bytes(GATHER_SHARE, SN)


def sync_param_bytes():
    return (
        AR_INTER_BYTES
        + EXP_GRAD * (DP - 1) / DP
        + (RS_SHARE / SN) * ((DP - 1) / DP + 2 * ((SN_PER_CP - 1) / SN_PER_CP))
    )


def ag_moe_time(bw_d2d, bw_param):
    return hier_ag(GATHER_EXP, EXP_PER_SN, bw_d2d, bw_param) + hier_ag(GATHER_SHARE, SN, bw_d2d, bw_param)


def ag_attn_time(ag_bytes, bw_d2d, bw_param):
    return hier_ag(ag_bytes, SN, bw_d2d, bw_param)


MOE_SYNC = EXP_AR_LAYER + hier_expert_rs(BW_OUT) + hier_dense_rs(RS_SHARE, BW_IN, BW_OUT)
ATTN_SYNC_CSA = hier_dense_rs(RS_ATTN_CSA, BW_IN, BW_OUT)
ATTN_SYNC_HCA = hier_dense_rs(RS_ATTN_HCA, BW_IN, BW_OUT)
# Backward attention window must finish this layer's MoE sync and prefetch
# the previous layer's MoE weights. HCA attention backward is the tight window.
HCA_BWD_NEED = MOE_SYNC + AG_MOE / BW_OUT
CSA_BWD_NEED = MOE_SYNC + AG_MOE / BW_OUT
HCA_BWD_EXPOSE = max(0.0, HCA_BWD_NEED - 2 * LAST_ATTN_HCA)
CSA_BWD_EXPOSE = max(0.0, CSA_BWD_NEED - 2 * LAST_ATTN_CSA)
MOE_BWD_NEED_CSA = max(ATTN_SYNC_CSA, ag_attn_time(AG_ATTN_CSA, BW_IN, BW_OUT))
MOE_BWD_NEED_HCA = max(ATTN_SYNC_HCA, ag_attn_time(AG_ATTN_HCA, BW_IN, BW_OUT))
MOE_BWD_EXPOSE = max(0.0, max(MOE_BWD_NEED_CSA, MOE_BWD_NEED_HCA) - 2 * LAST_MOE)
# Layer 1 is taken as CSA, so every HCA attention-backward window also prefetches
# the preceding layer's MoE weights.
EXPOSE_HCA = N_HCA * HCA_BWD_EXPOSE
EXPOSE_CSA = N_CSA * CSA_BWD_EXPOSE
EXPOSE_MOE_BWD = L * MOE_BWD_EXPOSE
# Step start: embedding AG, then layer-1 attention AG that embedding forward cannot cover.
EXPOSE_START = AG_EMB / BW_OUT + max(0.0, AG_ATTN_CSA / BW_OUT - T_EMBED_FWD)
# Step end: layer-1 attention RS left after embedding backward, then embedding RS.
EXPOSE_END = max(0.0, ATTN_SYNC_CSA - T_EMBED_BWD) + hier_dense_rs(RS_EMB, BW_IN, BW_OUT)
EXPOSED = EXPOSE_START + EXPOSE_END + EXPOSE_HCA + EXPOSE_CSA + EXPOSE_MOE_BWD
DENSE_LAYER_GRAD = (P_ATTN + P_ROUTER + P_SHARED) / L * RS_BYTES
CP_INTRA = DENSE_LAYER_GRAD / BW_IN
CP_INTER = 2 * ((SN_PER_CP - 1) / SN_PER_CP) * (DENSE_LAYER_GRAD / SN) / BW_OUT
CP_AR_LAYER = 2 * CP_INTRA + CP_INTER
CP_BYTES = ((S // 4) * HD + (S // 4) * IDX_D) * B
EP_BYTES = max(T * TOPK, RT) * H * 3


def vis_idx(rank):
    base = rank * T
    total = 0
    for j in range(T):
        total += min(S // 4, (base + j + 1) // 4)
    return total / T


def vis_hca(rank):
    base = rank * T
    total = 0
    for j in range(T):
        total += min(S // 128, (base + j + 1) // 128)
    return total / T + WIN


ACT = {
    "mHC 残差": L * HC * T * H * B,
    "RMSNorm 输出": L * 2 * T * H * B,
    "Q latent": L * T * Q_LORA * B,
    "Q 上投影": L * T * HEADS * HD * B,
    "注意力输出": L * T * HEADS * HD * B,
    "输出 latent": L * T * O_GROUPS * O_LORA * B,
    "CSA 压缩 KV": N_CSA * (S // 4) * HD * B,
    "Indexer key": N_CSA * (S // 4) * IDX_D * B,
    "HCA 压缩 KV": N_HCA * (S // 128) * HD * B,
    "路由专家输入": L * RT * H * B,
    "共享专家输入": L * T * H * B,
    "MoE 中间量": L * (RT * 2 * INTER * B + RT * INTER * B + RT * H * B + T * 2 * INTER * B + T * INTER * B),
    "Indexer 分数": N_CSA * T * vis_idx(CP - 1) * B,
    "CSA 分数": N_CSA * T * (TOPK_IDX + WIN) * HEADS * B,
    "HCA 分数": N_HCA * T * vis_hca(CP - 1) * HEADS * B,
}
TOTAL_ACT = sum(ACT.values())
HCA_SCORE_LAYER = T * vis_hca(CP - 1) * HEADS * B
RELOAD_BUFS = 2
RELOAD_BUF = RELOAD_BUFS * HCA_SCORE_LAYER
RESIDENT = ROOM - RELOAD_BUF
OFF_ALL = TOTAL_ACT - RESIDENT
KEEP_SEL = (
    ACT["mHC 残差"] + ACT["Q latent"] + ACT["注意力输出"] + ACT["CSA 压缩 KV"]
    + ACT["Indexer key"] + ACT["HCA 压缩 KV"] + ACT["路由专家输入"] + ACT["共享专家输入"]
    + L * T * HEADS * 4 + L * T * HD * B + N_CSA * T * TOPK_IDX * 4 + L * T * TOPK * 4
)
OFF_SEL = max(0.0, KEEP_SEL - ROOM)
PEAK_HCA = (T * vis_hca(CP - 1) * HEADS * B) / (2 * LAST["t_hca"])
PEAK_KV = CP_BYTES / (2 * EARLY["t_csa"])
PEAK_ROUTE = (RT * H * B) / (2 * LAST["t_moe"])
AVG_ALL = OFF_ALL / BWD_TIME
AVG_SEL = OFF_SEL / BWD_TIME


def step_mfu(extra):
    step = FWD_TIME + BWD_TIME + EXPOSED + extra
    return step, MODEL / (PEAK * step)


STEP_ALL, MFU_ALL = step_mfu(0)
STEP_SEL, MFU_SEL = step_mfu(TIME_SEL)
STEP_FULL, MFU_FULL = step_mfu(TIME_FULL)

BW_H2D = 160e9
BW_D2D80 = BW_D2D_RAW * 0.80
BW_POOL = BW_D2D_RAW / 8 * 0.70
BW_CACHE_SHARE = BW_D2D80 / 2
BW_POOL_SHARE = BW_POOL / 2

# Last-rank CP/EP activation communication. EP stays inside the supernode on D2D.
# CP spans two supernodes: half the remote compressed KV crosses the parameter plane.
EP_SEND = T * TOPK * H * B
EP_RECV = RT * H * B
CP_RANKS_INTRA = SN - 1
CP_RANKS_INTER = SN
CSA_KV_BYTES = ((S // 4) * HD + (S // 4) * IDX_D) * B
HCA_KV_BYTES = (S // 128) * HD * B
PROJ_CSA = bound(
    ATTN_CSA, ETA_GEMM,
    gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
    + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
    + 2 * gemm_bytes(T, H, 2 * HD) + gemm_bytes(T, Q_LORA, IDX_H * IDX_D)
    + gemm_bytes(T, H, IDX_H) + 2 * gemm_bytes(T, H, 2 * IDX_D),
    BW_OUT,
)
PROJ_HCA = bound(
    ATTN_HCA, ETA_GEMM,
    gemm_bytes(T, H, Q_LORA) + gemm_bytes(T, Q_LORA, HEADS * HD) + gemm_bytes(T, H, HD)
    + gemm_bytes(T, HEADS * HD, O_LORA) + gemm_bytes(T, O_GROUPS * O_LORA, H)
    + 2 * gemm_bytes(T, H, HD),
    BW_OUT,
)


def ep_layer_time(bw_d2d):
    # Full duplex: one all-to-all takes max(send, recv) on the unidirectional D2D bandwidth.
    # Forward is dispatch plus combine; backward repeats the same two exchanges.
    return 2 * max(EP_SEND, EP_RECV) / bw_d2d


def cp_gather_time(full_bytes, bw_d2d, bw_param, fsdp_scale_out_bytes=0.0):
    intra = full_bytes * CP_RANKS_INTRA / CP
    inter = full_bytes * CP_RANKS_INTER / CP
    # Hierarchical prefetch scale-out shares the parameter plane with the cross-supernode half.
    param = (inter + fsdp_scale_out_bytes) / bw_param if fsdp_scale_out_bytes else inter / bw_param
    return intra / bw_d2d + param


EP_CHUNKS = 2  # PP=1: split the local token axis so dispatch/combine overlap the other chunk.


def layer_is_hca(layer):
    # 30 CSA and 31 HCA. Layer 1 is CSA.
    if layer == 1:
        return False
    return layer % 2 == 0 or layer == 61


def attn_ag_plane_bytes(is_hca, ag_on_d2d):
    ag = AG_ATTN_HCA if is_hca else AG_ATTN_CSA
    if ag_on_d2d:
        return ag, 0.0
    return ag, hier_scale_out_bytes(ag, SN)


def cp_gather_shared(kv_bytes, is_hca, bw_d2d, bw_param, ag_on_d2d, extra_d2d=0.0):
    # Prefetch of the next layer shares the MoE window with that layer's attention AllGather.
    # extra_d2d is other D2D traffic in the same window, such as the middle EP chunks.
    intra = kv_bytes * CP_RANKS_INTRA / CP
    inter = kv_bytes * CP_RANKS_INTER / CP
    ag_d2d, ag_param = attn_ag_plane_bytes(is_hca, ag_on_d2d)
    return plane_time([intra, ag_d2d, extra_d2d], bw_d2d) + plane_time([inter, ag_param], bw_param)


def ep_middle_bytes():
    # Two chunks: the hidden middle is one dispatch chunk plus one combine chunk.
    return max(EP_SEND, EP_RECV)


def bwd_ag_time(bw_d2d, bw_param, ag_on_d2d):
    if ag_on_d2d:
        attn = max(AG_ATTN_CSA, AG_ATTN_HCA) / bw_d2d
        moe = AG_MOE / bw_d2d
    else:
        attn = ag_attn_time(max(AG_ATTN_CSA, AG_ATTN_HCA), bw_d2d, bw_param)
        moe = ag_moe_time(bw_d2d, bw_param)
    return L * (attn + moe)


def ep_chunk_ends(ep):
    # First dispatch chunk and last combine chunk stay on the critical path.
    return ep / EP_CHUNKS


def cp_ep_comm(bw_d2d, bw_param, ag_on_d2d=False, spill_hca=0.0, spill_csa=0.0, share_bwd=False):
    ep = ep_layer_time(bw_d2d)
    # Layer 1 compressed KV exists only after this layer's projection, so that gather stays exposed.
    csa_g = cp_gather_time(CSA_KV_BYTES, bw_d2d, bw_param)
    hca_g = cp_gather_time(HCA_KV_BYTES, bw_d2d, bw_param)
    fwd = csa_g
    ep_fwd = 0.0
    for layer in range(1, L + 1):
        ends = ep_chunk_ends(ep)
        middle = ep - ends
        nxt = 0.0
        if layer < L:
            nxt_hca = layer_is_hca(layer + 1)
            kv = HCA_KV_BYTES if nxt_hca else CSA_KV_BYTES
            # Middle EP chunks, next CP gather, and next attention AllGather share this MoE window.
            nxt = cp_gather_shared(kv, nxt_hca, bw_d2d, bw_param, ag_on_d2d, ep_middle_bytes())
        else:
            nxt = ep_middle_bytes() / bw_d2d
        tail = max(0.0, nxt - LAST_MOE)
        fwd += ends + tail
        ep_fwd += ends + max(0.0, ep_middle_bytes() / bw_d2d - LAST_MOE)
    # Backward EP carries activation gradients. Combine-bwd waits for the expert input gradient,
    # and dispatch-bwd must finish before the previous layer. Only the middle chunks overlap
    # this layer's MoE backward compute. The first and last chunks stay on the critical path.
    # Backward runs from layer 61 to layer 1. Layer 61 EP starts before any attention-window spill.
    # Later layers start after the previous attention window; leftover FSDP sync then shares the planes.
    bwd_ep = 0.0
    bwd_cp = 0.0
    for layer in range(L, 0, -1):
        share = share_bwd
        if not share and layer < L:
            prev = layer + 1
            spill = spill_hca if layer_is_hca(prev) else spill_csa
            share = spill > 0.0
        bw_ep = bw_d2d / 2 if share else bw_d2d
        ep_b = ep_layer_time(bw_ep)
        ends = ep_chunk_ends(ep_b)
        # MoE backward also issues this layer's attention ReduceScatter and the attention AllGather.
        attn_bytes = (RS_ATTN_HCA if layer_is_hca(layer) else RS_ATTN_CSA) + (
            AG_ATTN_HCA if layer_is_hca(layer) else AG_ATTN_CSA
        )
        middle = plane_time([ep_middle_bytes(), attn_bytes], bw_ep)
        bwd_ep += ends + max(0.0, middle - 2 * LAST_MOE)
        share_cp = share_bwd
        if not share_cp:
            spill = spill_hca if layer_is_hca(layer) else spill_csa
            share_cp = spill > 0.0
        gather = cp_gather_time(
            HCA_KV_BYTES if layer_is_hca(layer) else CSA_KV_BYTES,
            bw_d2d / 2 if share_cp else bw_d2d,
            bw_param / 2 if share_cp else bw_param,
        )
        if layer == 1:
            window = T_EMBED_BWD
        else:
            prev = layer - 1
            window = 2 * LAST_MOE + 2 * (LAST_ATTN_HCA if layer_is_hca(prev) else LAST_ATTN_CSA)
        bwd_cp += max(0.0, gather - window)
    bwd = bwd_ep + bwd_cp
    return fwd, bwd, ep, csa_g, hca_g, ep_fwd
PEAK_IDX = (T * vis_idx(CP - 1) * B) / (2 * LAST["t_csa"])
PEAK_CSA_SCORE = (T * (TOPK_IDX + WIN) * HEADS * B) / (2 * LAST["t_csa"])
MOE_MID_LAYER = RT * 2 * INTER * B + RT * INTER * B + RT * H * B + T * 2 * INTER * B + T * INTER * B
PEAK_MOE_MID = MOE_MID_LAYER / (2 * LAST["t_moe"])
# Complete HBM reservation at the HCA-attention backward peak.
# Prefetched FSDP weights stay inside RESERVE. The remainder is the FSDP state budget.
HBM_PRIORITY = (
    ACT["mHC 残差"] + ACT["CSA 压缩 KV"] + ACT["Indexer key"] + ACT["HCA 压缩 KV"]
    + ACT["注意力输出"] + ACT["Q latent"] + ACT["共享专家输入"]
)
HCA_ATTN_OFF = HCA_SCORE_LAYER + T * HEADS * HD * B + T * O_GROUPS * O_LORA * B + 2 * T * H * B
HCA_LAYER_OFF = HCA_ATTN_OFF + MOE_MID_LAYER + RT * H * B
HCA_BWD_GRAD = (
    HCA_SCORE_LAYER + T * HEADS * HD * B + T * HEADS * HD * B + T * O_GROUPS * O_LORA * B
    + (S // 128) * HD * B + HC * T * H * B + T * Q_LORA * B
)
HBM_PEAK = HBM_PRIORITY + HCA_ATTN_OFF + HCA_LAYER_OFF + HCA_BWD_GRAD + RESERVE + CP_BYTES
FSDP_STATE_CAP = HBM - HBM_PEAK
DENSE_SHARD = SN
EXPERT_SHARD = 32
DENSE_STATE = P_DENSE / DENSE_SHARD * STATE_BYTES
EXPERT_FSDP_RESERVE = FSDP_STATE_CAP - DENSE_STATE
EXPERT_STATE_32 = P_EXP / EXPERT_SHARD * STATE_BYTES
EXPERT_STATE_16 = P_EXP / 16 * STATE_BYTES
FSDP_STATE_32 = DENSE_STATE + EXPERT_STATE_32
TIME_H2D = T_HCA + T_MOE
KEEP_H2D = TOTAL_ACT - ACT["HCA 分数"] - ACT["MoE 中间量"]


AR_INTRA_BYTES = 2 * (EXP_PER_SN - 1) / EXP_PER_SN * EXP_GRAD
AR_INTER_BYTES = 2 * ((SN_PER_CP - 1) / SN_PER_CP) * EXP_GRAD


def plane_time(byte_flows, bw):
    # Concurrent flows on one plane split bandwidth. The plane stays busy until every byte crosses,
    # so the makespan is the sum of bytes divided by the plane bandwidth.
    return sum(b for b in byte_flows if b > 0) / bw


SYNC_D2D = (AR_INTRA_BYTES + RS_SHARE) / BW_IN
SYNC_PARAM = sync_param_bytes() / BW_OUT
AG_MOE_HIER = ag_moe_time(BW_IN, BW_OUT)
AG_ATTN_HIER = ag_attn_time(max(AG_ATTN_CSA, AG_ATTN_HCA), BW_IN, BW_OUT)
AG_EMB_HIER = ag_attn_time(AG_EMB, BW_IN, BW_OUT)


def fsdp_breakdown(bw_param=None, bw_d2d=None, ag_on_d2d=False):
    bw_param = BW_OUT if bw_param is None else bw_param
    bw_d2d = BW_IN if bw_d2d is None else bw_d2d
    # Hierarchical sync is staged: intra-supernode on D2D, then cross-supernode on the parameter plane.
    # Baseline through optimization 3: prefetch is hierarchical. Scale-out shares the parameter plane
    # with that cross-supernode sync. Optimization 4 puts the whole prefetch on D2D.
    # Expert holder reduce is AR_INTRA. Dense MoE reduce-scatter starts on D2D.
    # Expert FSDP reduce-scatter stays on the parameter plane: DP peers are in other supernodes.
    sync_d2d = (AR_INTRA_BYTES + RS_SHARE) / bw_d2d
    sync_bytes = sync_param_bytes()
    if ag_on_d2d:
        ag_moe_t = AG_MOE / bw_d2d
        ag_attn_t = max(AG_ATTN_CSA, AG_ATTN_HCA) / bw_d2d
        ag_emb_t = AG_EMB / bw_d2d
        ag_attn_csa_t = AG_ATTN_CSA / bw_d2d
        need = sync_d2d + max(sync_bytes / bw_param, ag_moe_t)
    else:
        so = moe_ag_scale_out_bytes()
        broadcast = AG_MOE / bw_d2d
        param_stage = plane_time([sync_bytes, so], bw_param)
        # The short scale-out finishes first under equal share, then D2D broadcast can overlap
        # the remaining parameter-plane sync.
        so_done = (2 * so / bw_param) if so < sync_bytes else param_stage
        ag_moe_t = ag_moe_time(bw_d2d, bw_param)
        ag_attn_t = ag_attn_time(max(AG_ATTN_CSA, AG_ATTN_HCA), bw_d2d, bw_param)
        ag_emb_t = ag_attn_time(AG_EMB, bw_d2d, bw_param)
        ag_attn_csa_t = ag_attn_time(AG_ATTN_CSA, bw_d2d, bw_param)
        need = sync_d2d + max(param_stage, so_done + broadcast)
    hca_ex = max(0.0, need - 2 * LAST_ATTN_HCA)
    csa_ex = max(0.0, need - 2 * LAST_ATTN_CSA)
    attn_sync = max(
        hier_dense_rs(RS_ATTN_CSA, bw_d2d, bw_param),
        hier_dense_rs(RS_ATTN_HCA, bw_d2d, bw_param),
    )
    moe_need = max(attn_sync, ag_attn_t)
    moe_ex = max(0.0, moe_need - 2 * LAST_MOE)
    fwd_ex = (
        N_CSA * max(0.0, ag_moe_t - LAST_ATTN_CSA)
        + N_HCA * max(0.0, ag_moe_t - LAST_ATTN_HCA)
        + L * max(0.0, ag_attn_t - LAST_MOE)
    )
    start = ag_emb_t + max(0.0, ag_attn_csa_t - T_EMBED_FWD)
    end = max(0.0, hier_dense_rs(RS_ATTN_CSA, bw_d2d, bw_param) - T_EMBED_BWD) + hier_dense_rs(RS_EMB, bw_d2d, bw_param)
    parts = {
        "HCA 反向窗口": N_HCA * hca_ex,
        "CSA 反向窗口": N_CSA * csa_ex,
        "MoE 反向窗口": L * moe_ex,
        "前向露出": fwd_ex,
        "步尾同步": end,
        "步首汇聚": start,
    }
    return {
        "need": need,
        "parts": parts,
        "exposed": sum(parts.values()),
        "ag_moe_t": ag_moe_t,
        "ag_attn_t": ag_attn_t,
    }


def fsdp_exposed(bw_ag, bw_param=None, bw_d2d=None, ag_on_d2d=False):
    return fsdp_breakdown(bw_param, bw_d2d, ag_on_d2d)["exposed"]


BASE_WIN = fsdp_breakdown(BW_OUT, BW_IN, False)
HCA_BWD_NEED = BASE_WIN["need"]
CSA_BWD_NEED = HCA_BWD_NEED
HCA_BWD_EXPOSE = BASE_WIN["parts"]["HCA 反向窗口"] / N_HCA
CSA_BWD_EXPOSE = BASE_WIN["parts"]["CSA 反向窗口"] / N_CSA
EXPOSE_HCA = BASE_WIN["parts"]["HCA 反向窗口"]
EXPOSE_CSA = BASE_WIN["parts"]["CSA 反向窗口"]
EXPOSE_START = BASE_WIN["parts"]["步首汇聚"]
EXPOSE_END = BASE_WIN["parts"]["步尾同步"]
MOE_BWD_EXPOSE = BASE_WIN["parts"]["MoE 反向窗口"] / L
EXPOSED = BASE_WIN["exposed"]


def mfu_with(exposed, extra):
    step = FWD_TIME + BWD_TIME + exposed + extra
    return step, MODEL / (PEAK * step)


# Baseline and optimization 1 do not put activation traffic on D2D.
# Cache and pool offload share D2D with FSDP collectives, so those stages use half the D2D bandwidth.
BW_CACHE_FSDP = BW_D2D80 / 2
BW_POOL_FSDP = BW_IN / 2
EXPOSED_PARAM = fsdp_exposed(BW_OUT, BW_OUT, BW_IN, False)
EXPOSED_CACHE = fsdp_exposed(BW_OUT, BW_OUT, BW_CACHE_FSDP, False)
EXPOSED_POOL = fsdp_exposed(BW_OUT, BW_OUT, BW_POOL_FSDP, False)
EXPOSED_BUS = fsdp_exposed(BW_CACHE_FSDP, BW_OUT, BW_CACHE_FSDP, True)
# Full recompute has no activation traffic on D2D, so the prefetch-plane comparison keeps the full D2D bandwidth.
EXPOSED_HIER_RECOMPUTE = fsdp_exposed(BW_OUT, BW_OUT, BW_D2D80, False)
EXPOSED_BUS_RECOMPUTE = fsdp_exposed(BW_D2D80, BW_OUT, BW_D2D80, True)
# Slides 8, 11 and 12 still read the early full-retain step. Refresh it from the same window model.
EXPOSED = EXPOSED_PARAM


def stage_step(exposed, extra, bw_d2d, ag_on_d2d=False, recompute="none"):
    win = fsdp_breakdown(BW_OUT, bw_d2d, ag_on_d2d)
    spill_hca = win["parts"]["HCA 反向窗口"] / N_HCA
    spill_csa = win["parts"]["CSA 反向窗口"] / N_CSA
    fwd_comm, bwd_comm, _, _, _, ep_fwd = cp_ep_comm(
        bw_d2d, BW_OUT, ag_on_d2d, spill_hca, spill_csa
    )
    extra_comm = fwd_comm if recompute == "full" else ep_fwd if recompute == "ep" else 0.0
    step = FWD_COMPUTE + BWD_COMPUTE + fwd_comm + bwd_comm + exposed + extra + extra_comm
    return step, MODEL / (PEAK * step), fwd_comm, bwd_comm, extra_comm


BW_CM = BW_PARAM_RAW * 0.95
BW_PARAM_HALF = BW_PARAM_RAW * 0.50
FWD_COMM_BASE, BWD_COMM_BASE, EP_BASE, CP_CSA_BASE, CP_HCA_BASE, EP_FWD_BASE = cp_ep_comm(
    BW_IN, BW_OUT, False, HCA_BWD_EXPOSE, CSA_BWD_EXPOSE
)
FWD_TIME = FWD_COMPUTE + FWD_COMM_BASE
BWD_TIME = BWD_COMPUTE + BWD_COMM_BASE
AVG_ALL = OFF_ALL / BWD_TIME
AVG_SEL = OFF_SEL / BWD_TIME
TIME_FULL = FWD_COMPUTE + FWD_COMM_BASE
TIME_H2D = T_HCA + T_MOE + EP_FWD_BASE
TIME_SEL = TIME_SEL + EP_FWD_BASE
STEP_ALL, MFU_ALL = mfu_with(EXPOSED, 0.0)
STEP_SEL, MFU_SEL = mfu_with(EXPOSED, TIME_SEL)
STEP_FULL, MFU_FULL = mfu_with(EXPOSED, TIME_FULL)
STEP_BASE, MFU_BASE, _, _, RECOMP_BASE = stage_step(EXPOSED_PARAM, FWD_COMPUTE, BW_IN, False, "full")
STEP_OPT1, MFU_OPT1, _, _, RECOMP_OPT1 = stage_step(EXPOSED_PARAM, T_HCA + T_MOE, BW_IN, False, "ep")
# Cache and pool offload share D2D with EP and intra-supernode CP, so those stages use the split bandwidth.
STEP_OPT2, MFU_OPT2, FWD_COMM_CACHE, BWD_COMM_CACHE, _ = stage_step(EXPOSED_CACHE, 0.0, BW_CACHE_SHARE, False)
STEP_POOL, MFU_POOL, FWD_COMM_POOL, BWD_COMM_POOL, RECOMP_POOL = stage_step(EXPOSED_POOL, T_HCA + T_MOE, BW_IN / 2, False, "ep")
STEP_OPT3, MFU_OPT3, FWD_COMM_BUS, BWD_COMM_BUS, _ = stage_step(EXPOSED_BUS, 0.0, BW_CACHE_SHARE, True)
STEP_BUS_SEL, MFU_BUS_SEL, _, _, _ = stage_step(EXPOSED_BUS, TIME_SEL - EP_FWD_BASE, BW_D2D80, True, "ep")
STEP_BUS_FULL, MFU_BUS_FULL, _, _, _ = stage_step(EXPOSED_BUS_RECOMPUTE, FWD_COMPUTE, BW_D2D80, True, "full")
STEP_CACHE_FULL, MFU_CACHE_FULL, _, _, _ = stage_step(EXPOSED_HIER_RECOMPUTE, FWD_COMPUTE, BW_D2D80, False, "full")


def grad_sync_time(bw_param, bw_d2d=None):
    bw_d2d = BW_IN if bw_d2d is None else bw_d2d
    ar = AR_INTRA_BYTES / bw_d2d + AR_INTER_BYTES / bw_param
    moe = L * (hier_expert_rs(bw_param) + hier_dense_rs(RS_SHARE, bw_d2d, bw_param) + ar)
    attn = N_CSA * hier_dense_rs(RS_ATTN_CSA, bw_d2d, bw_param) + N_HCA * hier_dense_rs(RS_ATTN_HCA, bw_d2d, bw_param)
    emb = 2 * hier_dense_rs(RS_EMB, bw_d2d, bw_param)
    return moe + attn + emb, ar


def bwd_cp_ep_traffic(bw_d2d, bw_param):
    # Bytes still cross the planes even when the transfer overlaps compute.
    ep = L * ep_layer_time(bw_d2d)
    cp = 0.0
    for layer in range(1, L + 1):
        kv = HCA_KV_BYTES if layer_is_hca(layer) else CSA_KV_BYTES
        cp += cp_gather_time(kv, bw_d2d, bw_param)
    return ep + cp


def pipe_step(bw_param, bw_d2d=None):
    bw_d2d = BW_D2D80 if bw_d2d is None else bw_d2d
    sync, ar = grad_sync_time(bw_param, bw_d2d)
    start = AG_EMB / bw_d2d + max(0.0, AG_ATTN_CSA / bw_d2d - T_EMBED_FWD)
    fwd_comm, _, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, bw_param, True)
    # Opt 5 keeps gradient sync in flight across backward, so CP/EP share both planes with it.
    _, bwd_comm, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, bw_param, True, share_bwd=True)
    bwd_wall = BWD_COMPUTE + bwd_comm
    traffic = bwd_cp_ep_traffic(BW_CACHE_SHARE, bw_param) + bwd_ag_time(BW_CACHE_SHARE, bw_param, True)
    # Equal share: sync finishes after its own bytes, backward CP/EP, and backward AllGather.
    tail = max(0.0, sync + traffic - bwd_wall)
    step = FWD_COMPUTE + fwd_comm + bwd_wall + tail + start
    return step, MODEL / (PEAK * step), sync, ar, tail


SYNC_BASE, AR_BASE = grad_sync_time(BW_OUT, BW_IN)
SYNC_160, AR_160 = grad_sync_time(BW_OUT, BW_CACHE_FSDP)
SYNC_190, AR_190 = grad_sync_time(BW_CM, BW_CACHE_FSDP)
STEP_OPT4, MFU_OPT4, _, _, TAIL_OPT4 = pipe_step(BW_OUT, BW_CACHE_FSDP)
STEP_OPT5, MFU_OPT5, _, _, TAIL_OPT5 = pipe_step(BW_CM, BW_CACHE_FSDP)
SYNC_HALF, AR_HALF = grad_sync_time(BW_PARAM_HALF, BW_CACHE_FSDP)
STEP_OPT7, MFU_OPT7, _, _, TAIL_OPT7 = pipe_step(BW_PARAM_HALF, BW_CACHE_FSDP)
_, BWD_COMM_OPT5, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, BW_OUT, True, share_bwd=True)
_, BWD_COMM_OPT6, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, BW_CM, True, share_bwd=True)
_, BWD_COMM_OPT7, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, BW_PARAM_HALF, True, share_bwd=True)
FWD_COMM_OPT6, _, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, BW_CM, True)
FWD_COMM_OPT7, _, _, _, _, _ = cp_ep_comm(BW_CACHE_SHARE, BW_PARAM_HALF, True)
SYNC_TRAFFIC_OPT5 = bwd_cp_ep_traffic(BW_CACHE_SHARE, BW_OUT) + bwd_ag_time(BW_CACHE_SHARE, BW_OUT, True)
SYNC_TRAFFIC_OPT6 = bwd_cp_ep_traffic(BW_CACHE_SHARE, BW_CM) + bwd_ag_time(BW_CACHE_SHARE, BW_CM, True)
SYNC_TRAFFIC_OPT7 = bwd_cp_ep_traffic(BW_CACHE_SHARE, BW_PARAM_HALF) + bwd_ag_time(BW_CACHE_SHARE, BW_PARAM_HALF, True)
SYNC_DONE_OPT5 = SYNC_160 + SYNC_TRAFFIC_OPT5
SYNC_DONE_OPT6 = SYNC_190 + SYNC_TRAFFIC_OPT6
SYNC_DONE_OPT7 = SYNC_HALF + SYNC_TRAFFIC_OPT7
TRAIN_TOKENS = 534e12
TOKENS_PER_STEP = DP * S
TRAIN_STEPS = TRAIN_TOKENS / TOKENS_PER_STEP


def train_days(step):
    return TRAIN_STEPS * step / 86400


def rgb(value):
    return RGBColor(int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16))


def set_font(run, size, bold, color):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)
    rpr = run._r.get_or_add_rPr()
    for tag in ("latin", "ea", "cs"):
        el = rpr.find(qn(f"a:{tag}"))
        if el is None:
            el = OxmlElement(f"a:{tag}")
            rpr.append(el)
        el.set("typeface", FONT)


def text(slide, x, y, w, h, value, size=13, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    frame = box.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(0))
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def box(slide, x, y, w, h, value, fill, color=INK, size=10, bold=True):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.color.rgb = rgb(NAVY)
    shape.line.width = Pt(0.75)
    frame = shape.text_frame
    frame.clear()
    frame.word_wrap = True
    frame.vertical_anchor = MSO_ANCHOR.MIDDLE
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(frame, margin, Emu(40000))
    p = frame.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    run = p.add_run()
    run.text = value
    set_font(run, size, bold, color)
    return shape


def chrome(slide, page, title, foot):
    text(slide, 0.38, 0.12, 12.5, 0.40, title, 20, True, NAVY)
    rect(slide, 0.38, 0.54, 1.15, 0.035, RED)
    text(slide, 0.38, 7.08, 0.40, 0.26, f"{page:02d}", 12, True, RED)
    text(slide, 0.82, 7.08, 10.6, 0.26, foot, 10, False, MUTED)
    if LOGO.exists():
        slide.shapes.add_picture(str(LOGO), Inches(11.85), Inches(7.05), Inches(1.05), Inches(0.24))


def set_cell(cell, value, size, bold, color, fill):
    cell.text = ""
    cell.vertical_anchor = MSO_ANCHOR.MIDDLE
    cell.fill.solid()
    cell.fill.fore_color.rgb = rgb(fill)
    cell.margin_left = Emu(36000)
    cell.margin_right = Emu(28000)
    cell.margin_top = Emu(5000)
    cell.margin_bottom = Emu(5000)
    frame = cell.text_frame
    frame.word_wrap = True
    for i, line in enumerate(str(value).split("\n")):
        p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
        run = p.add_run()
        run.text = line
        set_font(run, size, bold, color)


def table(slide, x, y, w, h, rows, widths, size=10):
    shape = slide.shapes.add_table(len(rows), len(rows[0]), Inches(x), Inches(y), Inches(w), Inches(h))
    tbl = shape.table
    for i, width in enumerate(widths):
        tbl.columns[i].width = Inches(width)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            fill = NAVY if r == 0 else (ZEBRA if r % 2 == 0 else WHITE)
            set_cell(tbl.cell(r, c), value, size, r == 0 or c == 0, WHITE if r == 0 else INK, fill)


def pie(slide, x, y, w, h, labels, values, legend=True):
    data = CategoryChartData()
    data.categories = labels
    data.add_series("占比", values)
    chart = slide.shapes.add_chart(
        XL_CHART_TYPE.PIE, Inches(x), Inches(y), Inches(w), Inches(h), data
    ).chart
    chart.has_title = False
    chart.has_legend = legend
    if legend:
        chart.legend.position = XL_LEGEND_POSITION.BOTTOM
        chart.legend.include_in_layout = False
        chart.legend.font.size = Pt(9)
        chart.legend.font.name = FONT
    plot = chart.plots[0]
    plot.has_data_labels = True
    plot.data_labels.show_percentage = True
    plot.data_labels.show_value = False
    plot.data_labels.show_category_name = False
    plot.data_labels.font.size = Pt(9)
    plot.data_labels.font.name = FONT
    return chart


def card(slide, x, y, w, h, title, body, fill=TEAL_BG, title_color=TEAL):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.12, y + 0.08, w - 0.22, 0.26, title, 12, True, title_color)
    text(slide, x + 0.12, y + 0.36, w - 0.22, h - 0.44, body, 11, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    foot = "8M   CP=4096  DP=256  EP=512  FSDP   不均衡度0.3   口径见末页"

    s = prs.slides.add_slide(blank)
    chrome(s, 1, f"HBM 约束下全保留：cache 路径并发均分后，MFU {MFU_OPT2*100:.1f}%", foot)
    card(s, 0.38, 0.72, 4.05, 1.55, "HBM",
         f"激活额度 {gb(ROOM):.1f} GB。\n取回双缓冲 {gb(RELOAD_BUF):.1f} GB。\n驻留上限 {gb(RESIDENT):.1f} GB。\n单卡卸载 {gb(OFF_ALL):.0f} GB。")
    card(s, 4.58, 0.72, 4.15, 1.55, "H2D",
         f"峰值 {PEAK_HCA/1e9:.0f} GB/s。\n整段平均 {AVG_ALL/1e9:.0f} GB/s。\n峰值来自末段卡 HCA 分数。\n低于 cache 路径并发均分后的 {BW_CACHE_SHARE/1e9:.0f} GB/s。",
         GOLD_BG, GOLD)
    card(s, 8.88, 0.72, 4.05, 1.55, "MFU",
         f"cache 路径全保留 {MFU_OPT2*100:.1f}%。\n优化 1 选择性重计算 {MFU_OPT1*100:.1f}%。\n基线全层重计算 {MFU_BASE*100:.1f}%。\n有用模型 FLOPs {MODEL/1e15:.2f} PFLOP。")
    rows = [
        ["策略", "单卡保留", "单卡卸载", "峰值 H2D", "平均 H2D", "规划 MFU"],
        ["cache 路径全保留", f"{gb(TOTAL_ACT):.0f} GB", f"{gb(OFF_ALL):.0f} GB", f"{PEAK_HCA/1e9:.0f} GB/s", f"{AVG_ALL/1e9:.0f} GB/s", f"{MFU_OPT2*100:.1f}%"],
        ["优化 1 选择性重计算", f"{gb(KEEP_H2D):.0f} GB", "HCA 分数和 MoE 中间量重算", f"{PEAK_ROUTE/1e9:.0f} GB/s", "—", f"{MFU_OPT1*100:.1f}%"],
        ["基线全层重计算", "约 12 GB 残差", "0", "0", "0", f"{MFU_BASE*100:.1f}%"],
    ]
    table(s, 0.38, 2.48, 12.55, 1.85, rows, [2.3, 1.8, 1.8, 2.0, 2.0, 2.65], 11)
    text(s, 0.38, 4.55, 12.55, 2.25,
         "卸载原则：前向把激活写入 DRAM；反向 H2D 取回时，数据要先落入 HBM。激活额度里要留出取回缓冲，驻留激活不能占满。\n"
         f"在网 cache + L1.5 路径上，D2D 效率 80%，与集合通信并发时均分，取回可用 {BW_CACHE_SHARE/1e9:.0f} GB/s。最高峰值是末段卡 HCA 分数 {PEAK_HCA/1e9:.0f} GB/s，因此不重算。\n"
         f"MFU = 有用模型 FLOPs /（3.6 PFLOPS × 末段热卡一步时间）。有用 FLOPs 按各 CP 卡因果平均、专家均衡计算，为 {MODEL/1e15:.2f} PFLOP。\n"
         "cache 路径全保留一步更短，所以 MFU 高于优化 1 和基线全层重计算。优化 1 仍重算 HCA 分数和 MoE 中间量。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 2, "模型信息：40.15T DeepSeek-MoE，61 层 CSA/HCA，4096 路由专家", foot)
    rows = [
        ["项目", "取值", "项目", "取值"],
        ["hidden_size", "12288", "num_hidden_layers", "61：30 CSA + 31 HCA"],
        ["num_attention_heads", "192", "head_dim", "512"],
        ["qk_rope_head_dim", "64", "sliding_window", "128"],
        ["q_lora_rank", "2688", "o_lora_rank / o_groups", "1792 / 16"],
        ["index_n_heads", "64", "index_head_dim / index_topk", "128 / 1024"],
        ["CSA 压缩比", "4", "HCA 压缩比", "128"],
        ["n_routed_experts", "4096", "n_shared_experts", "1"],
        ["num_experts_per_tok", "74", "moe_intermediate_size", "4352"],
        ["vocab_size", "129280", "mHC 路数", "4"],
        ["总参数", f"{P_TOTAL/1e12:.2f} T", "CSA / HCA 单层参数", f"{P_CSA/1e6:.1f} M / {P_HCA/1e6:.1f} M"],
        ["注意力参数", f"{P_ATTN/1e9:.2f} B", "路由专家参数", f"{L*E*3*H*INTER/1e12:.2f} T"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.55, rows, [2.5, 3.7, 3.1, 3.45], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         "题目 JSON 未给 compress_ratios 和 hc_mult。层表按 30 层 CSA、31 层 HCA，压缩比 4 和 128，mHC 按 4 路。MTP 不计入这 61 层。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 3, "并行信息：CP=4096，DP=256，EP=512，FSDP 沿 DP 切开", foot)
    rows = [
        ["项目", "取值", "含义"],
        ["总卡数", "1,048,576 = 4096 × 256", "一个 DP 副本做一条 8M 序列的 CP"],
        ["CP", "4096", f"每卡 {T} token；因果可见范围随 CP rank 变化"],
        ["DP", "256", "FSDP 分片组；跨超节点"],
        ["EP", "512", f"每卡 {EXP} 个路由专家；一组 512 卡，四分之一个超节点"],
        ["TP / PP", "1 / 1", "题目未给，按不切张量、不切流水"],
        ["FSDP", "开启，沿 DP=256", "切开参数、FP32 梯度和优化器状态；激活留在本卡"],
        ["microbatch", "每个 DP 副本 1 条 8M 序列", "每卡 2048 token"],
        ["专家不均衡", "0.3，热卡/平均 = 1.3", f"均衡 {RT_BAL:,} token，热卡 {RT:,} token"],
        ["超节点映射", "超节点 2048 卡", "CP 组跨 2 个超节点；EP 组留在超节点内"],
        ["序列", "8M = 8,388,608", "CP 按连续 token 切分"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.35, rows, [2.2, 4.3, 6.25], 11)
    text(s, 0.38, 6.18, 12.55, 0.70,
         "一步时间由序列末段且专家负载最热的卡决定。前端 CP 卡因果窗口短，先算完后等待。同一 DP 副本内的 CP 卡保存同一份 FSDP 参数分片，反向还要把各 CP 段的梯度加总。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 4, "集群配置：3.6 PFLOPS，384 GB HBM，超节点 2048 卡", foot)
    rows = [
        ["项目", "取值", "本次有效值"],
        ["集群规模", "1,048,576 卡", "512 个超节点"],
        ["超节点", "2048 卡", "EP=512，一个超节点内 4 个 EP 组"],
        ["FP16 cube", "3.6 PFLOPS", "MFU 分母用这个峰值"],
        ["vector", "180 TFLOPS", "RMSNorm、SwiGLU 等向量算子"],
        ["HBM 容量", "384 GB", f"分片训练状态 {gb(STATE):.2f} GB，预留 24 GB，激活额度 {gb(ROOM):.1f} GB"],
        ["HBM 访存", "38.4 TB/s", "计算与通信并发时，计算可用带宽扣除通信带宽"],
        ["节点内带宽", "3600 GB/s，效率 70%", f"有效 {BW_IN/1e9:.0f} GB/s；通信并发时均分"],
        ["节点间带宽", "200 GB/s，效率 70%", f"有效 {BW_OUT/1e9:.0f} GB/s；通信并发时均分"],
        ["算力效率", "GEMM 80%，CSA 54.91%，HCA 71.39%", "效率只进入时间，不进入 MFU 分子"],
        ["H2D 上限", "cache 路径按 D2D 效率 80%", f"并发均分后 {BW_CACHE_SHARE/1e9:.0f} GB/s"],
        ["序列 / 精度", "8M，激活和参数汇聚按 FP16", "梯度同步按 FP32；分片状态 18 字节/参数"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.55, rows, [2.3, 5.0, 5.45], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         f"节点内带宽用于超节点内 EP、稠密梯度归约，以及层次化预取的 D2D 广播。CP=4096 跨 2 个超节点，压缩 KV 汇聚走节点间 {BW_OUT/1e9:.0f} GB/s。FSDP 跨超节点的远端分片和跨超节点梯度同步走参数面。同一平面上的通信并发时均分该平面带宽。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 5, "前向流程：金色标记是可卸载到 DRAM 的激活", foot)
    fwd = [
        (0.28, "输入残差\nmHC 4 路"),
        (2.42, "RMSNorm"),
        (4.56, "Q/KV 投影\n压缩 KV"),
        (6.70, "Indexer\n选 top-1024"),
        (8.84, "CSA / HCA\n核心注意力"),
        (10.98, "输出投影"),
    ]
    for x, label in fwd:
        box(s, x, 1.05, 1.78, 0.78, label, TEAL_BG, NAVY, 10)
    for x in (2.06, 4.20, 6.34, 8.48, 10.62):
        text(s, x, 1.25, 0.36, 0.30, "→", 14, True, RED, PP_ALIGN.CENTER)
    text(s, 0.30, 1.90, 12.4, 0.28, "可卸载：压缩 KV、Indexer key、Indexer 分数、注意力分数、Q 上投影、注意力输出、输出 latent", 11, True, GOLD)
    fwd2 = [
        (0.28, "残差相加"),
        (2.42, "RMSNorm"),
        (4.56, "路由\n每 token 选 74"),
        (6.70, "Dispatch\nEP=512"),
        (8.84, "共享专家 +\n路由专家 FFN"),
        (10.98, "Combine\n输出残差"),
    ]
    for x, label in fwd2:
        box(s, x, 2.40, 1.78, 0.78, label, BLUE_BG, NAVY, 10)
    for x in (2.06, 4.20, 6.34, 8.48, 10.62):
        text(s, x, 2.60, 0.36, 0.30, "→", 14, True, RED, PP_ALIGN.CENTER)
    text(s, 0.30, 3.25, 12.4, 0.28, "可卸载：共享专家输入、路由专家输入、gate/up/SwiGLU 中间量、专家输出", 11, True, GOLD)
    rows = [
        ["前向位置", "产生的激活", "全保留时", "选择性重计算时"],
        ["压缩与 Indexer", "压缩 KV、Indexer key、Indexer 分数", "DRAM 或 HBM", "KV 和 key 保留，分数重算"],
        ["核心注意力", "注意力分数、注意力输出", "DRAM 或 HBM", "输出保留，分数重算"],
        ["投影", "Q 上投影、输出 latent", "DRAM 或 HBM", "重算"],
        ["MoE", "专家输入、SwiGLU 中间量", "DRAM 或 HBM", "输入保留，中间量重算"],
        ["层间", "mHC 残差", "优先留 HBM", "留 HBM"],
    ]
    table(s, 0.28, 3.65, 12.75, 2.55, rows, [2.2, 4.3, 2.6, 3.65], 10)
    text(s, 0.38, 6.35, 12.55, 0.55,
         "D2H 发生在该激活生成之后、本层计算结束前。HBM 放得下就留下，放不下的写入 DRAM。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 6, "反向取回与计算掩盖：H2D 在消费前完成，带宽由窗口决定", foot)
    text(s, 0.38, 0.68, 12.5, 0.55,
         "前向用 D2H 把激活写入 DRAM，反向用 H2D 取回。取回必须在消费算子开始前结束，并与前一段计算重叠。重叠窗口内搬完，搬运就不进入临界路径。",
         12)
    text(s, 0.38, 1.28, 1.5, 0.28, "计算", 11, True, NAVY)
    rect(s, 1.90, 1.30, 4.30, 0.32, TEAL)
    text(s, 1.95, 1.32, 4.20, 0.28, "上一层反向计算", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 6.30, 1.30, 3.40, 0.32, TEAL)
    text(s, 6.35, 1.32, 3.30, 0.28, "本层反向消费", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 0.38, 1.72, 1.5, 0.28, "H2D 取回", 11, True, GOLD)
    rect(s, 1.90, 1.74, 4.30, 0.32, GOLD)
    text(s, 1.95, 1.76, 4.20, 0.28, "预取本层激活", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 6.30, 1.74, 3.40, 0.32, "C9A15B")
    text(s, 6.35, 1.76, 3.30, 0.28, "消费已取回数据", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 9.85, 1.28, 3.05, 0.78, "取回时间 ≤ 重叠窗口\n则计算不等待 H2D", 11, False, INK)
    text(s, 0.38, 2.20, 12.5, 0.85,
         "带宽公式：所需带宽 = 搬运字节 / 可重叠窗口。峰值带宽 = 单层取回字节 / 该算子反向时间。平均带宽 = 单卡卸载总量 / 反向计算时间。\n"
         f"本配置峰值：末段卡 HCA 分数 {gb(HCA_SCORE_LAYER):.2f} GB / {2*LAST['t_hca']*1e3:.2f} ms = {PEAK_HCA/1e9:.0f} GB/s。平均：卸载 {gb(OFF_ALL):.0f} GB / 反向 {BWD_TIME:.2f} s = {AVG_ALL/1e9:.0f} GB/s。",
         12)
    rows = [
        ["反向消费点", "需要的激活", "已卸载则", "未保留则"],
        ["专家 FFN 反向", "路由专家输入、SwiGLU 中间量", "上一层计算期间 H2D 取回", "由专家输入重算中间量"],
        ["CSA / HCA 反向", "压缩 KV、注意力分数", "上一层计算期间 H2D 取回", "重算分数"],
        ["Indexer / Q 投影", "Indexer key 与分数、Q 上投影", "消费前 H2D 取回", "由保留输入重算"],
        ["层间残差", "mHC 残差", "留在 HBM，不走 H2D", "—"],
    ]
    table(s, 0.28, 3.20, 12.75, 2.35, rows, [2.4, 3.9, 3.5, 2.95], 10)
    text(s, 0.38, 5.70, 12.55, 1.15,
         "前向 D2H 同理：激活生成后写入 DRAM，窗口是后续计算时间。所需 D2H 带宽 = 单层卸载字节 / 后续计算时间。\n"
         f"压缩 KV 优先留在 HBM。若前端卡卸载这 {gb(CP_BYTES):.2f} GB，窗口只有 {2*EARLY['t_csa']*1e3:.2f} ms，峰值会到 {PEAK_KV/1e9:.0f} GB/s。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 7, f"HBM 约束下的卸载清单：驻留 {gb(RESIDENT):.0f} GB，卸载 {gb(OFF_ALL):.0f} GB", foot)
    rows = [["激活", "单卡 61 层", "放置", "取回峰值 H2D", "不重算"]]
    placement = [
        ("HCA 分数", ACT["HCA 分数"], "DRAM", f"{PEAK_HCA/1e9:.0f} GB/s"),
        ("MoE 中间量", ACT["MoE 中间量"], "DRAM", f"{PEAK_MOE_MID/1e9:.0f} GB/s"),
        ("路由专家输入", ACT["路由专家输入"], f"HBM {gb(RESIDENT - (ACT['mHC 残差'] + ACT['CSA 压缩 KV'] + ACT['Indexer key'] + ACT['HCA 压缩 KV'] + ACT['注意力输出'] + ACT['Q latent'] + ACT['共享专家输入'])):.0f} GB，其余 DRAM", f"{PEAK_ROUTE/1e9:.0f} GB/s"),
        ("Indexer 分数", ACT["Indexer 分数"], "DRAM", f"{PEAK_IDX/1e9:.0f} GB/s"),
        ("CSA 压缩 KV", ACT["CSA 压缩 KV"], "HBM", "0，不卸载"),
        ("Indexer key", ACT["Indexer key"], "HBM", "0，不卸载"),
        ("CSA 分数", ACT["CSA 分数"], "DRAM", f"{PEAK_CSA_SCORE/1e9:.0f} GB/s"),
        ("Q 上投影", ACT["Q 上投影"], "DRAM", "低"),
        ("注意力输出", ACT["注意力输出"], "HBM", "0，不卸载"),
        ("mHC 残差", ACT["mHC 残差"], "HBM", "0，不卸载"),
        ("HCA KV / Q latent / 共享输入", ACT["HCA 压缩 KV"] + ACT["Q latent"] + ACT["共享专家输入"], "HBM", "0，不卸载"),
        ("输出 latent、RMSNorm", ACT["输出 latent"] + ACT["RMSNorm 输出"], "DRAM", "低"),
    ]
    for name, size, place, peak in placement:
        rows.append([name, f"{gb(size):.1f} GB", place, peak, "是"])
    table(s, 0.22, 0.66, 12.9, 4.35, rows, [3.3, 1.8, 3.3, 2.3, 2.2], 10)
    text(s, 0.38, 5.12, 12.55, 1.75,
         f"本层缓冲 = T × 可见 key × 头数 × 2 字节 = {T} × {vis_hca(CP-1):.0f} × {HEADS} × 2 = {gb(HCA_SCORE_LAYER):.2f} GB\n"
         f"双缓冲 = 2 × 本层缓冲 = 2 × {gb(HCA_SCORE_LAYER):.2f} = {gb(RELOAD_BUF):.2f} GB\n"
         f"驻留上限 = 激活额度 − 双缓冲 = {gb(ROOM):.1f} − {gb(RELOAD_BUF):.2f} = {gb(RESIDENT):.1f} GB\n"
         f"卸载 = 全保留激活 − 驻留上限 = {gb(TOTAL_ACT):.1f} − {gb(RESIDENT):.1f} = {gb(OFF_ALL):.1f} GB",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 8, "三种策略的空间、H2D 和 MFU", foot)
    rows = [
        ["项目", "全保留不重算", "选择性重计算", "全层重计算"],
        ["重算内容", "无", "分数、投影、MoE 中间量", "除残差外全部重算"],
        ["单卡激活", f"{gb(TOTAL_ACT):.0f} GB", f"{gb(KEEP_SEL):.0f} GB", "约 12 GB"],
        ["HBM 驻留上限", f"{gb(RESIDENT):.1f} GB", f"{gb(ROOM):.1f} GB", f"{gb(ROOM):.1f} GB"],
        ["H2D 取回缓冲", f"{gb(RELOAD_BUF):.1f} GB 双缓冲", f"{gb(RT*H*B):.1f} GB，24 GB 预留可覆盖", "0"],
        ["单卡卸载", f"{gb(OFF_ALL):.0f} GB", f"{gb(OFF_SEL):.0f} GB", "0"],
        ["峰值 H2D", f"{PEAK_HCA/1e9:.0f} GB/s", f"{PEAK_ROUTE/1e9:.0f} GB/s", "0"],
        ["平均 H2D", f"{AVG_ALL/1e9:.0f} GB/s", f"{AVG_SEL/1e9:.0f} GB/s", "0"],
        ["重计算时间", "0", f"{TIME_SEL:.2f} s", f"{TIME_FULL:.2f} s"],
        ["一步时间", f"{STEP_ALL:.2f} s", f"{STEP_SEL:.2f} s", f"{STEP_FULL:.2f} s"],
        ["规划 MFU", f"{MFU_ALL*100:.1f}%", f"{MFU_SEL*100:.1f}%", f"{MFU_FULL*100:.1f}%"],
        ["相对全重计算", f"+{(MFU_ALL-MFU_FULL)*100:.1f} 个百分点", f"+{(MFU_SEL-MFU_FULL)*100:.1f} 个百分点", "基线"],
    ]
    table(s, 0.28, 0.68, 12.75, 5.15, rows, [2.3, 3.4, 3.6, 3.45], 11)
    text(s, 0.38, 6.00, 12.55, 0.85,
         f"本页全保留按基线 D2D 70% 和层次化预取计。MFU 从全层重计算的 {MFU_FULL*100:.1f}% 提到 {MFU_ALL*100:.1f}%，相对提升 {(MFU_ALL/MFU_FULL-1)*100:.0f}%。前提是 H2D 峰值能到 {PEAK_HCA/1e9:.0f} GB/s，且 DRAM 能放下单卡 {gb(OFF_ALL):.0f} GB。cache 路径全保留见第 1 页和第 15 页。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 9, "FSDP 分片：参数、FP32 梯度和优化器状态沿 DP=256 切开", foot)
    text(s, 0.32, 0.62, 12.7, 0.42,
         f"EP=512 先把 4096 个路由专家放到每卡 {EXP} 个。FSDP 再沿 DP=256 切开本卡参数、梯度和优化器状态。同一 DP 副本里的 CP 卡保存同一份参数分片。激活按本卡 token 和专家负载存放。",
         12)
    rows = [
        ["分片对象", "FSDP 前每卡", "DP=256 分片后", "常驻格式"],
        ["注意力、路由、共享专家", f"{P_DENSE/1e9 - P_EMBED/1e9:.2f} B", f"{(P_ATTN+P_ROUTER+P_SHARED)/DP/1e9:.3f} B", "FP16 参数分片"],
        ["嵌入和输出头", f"{P_EMBED/1e9:.2f} B", f"{P_EMBED/DP/1e9:.3f} B", "FP16 参数分片"],
        [f"本卡 {EXP} 个路由专家", f"{P_EXP/1e9:.2f} B", f"{P_EXP/DP/1e9:.3f} B", "FP16 参数分片"],
        ["参数合计", f"{P_LOCAL/1e9:.2f} B", f"{P_LOCAL/DP/1e9:.3f} B", f"训练状态 {gb(STATE):.2f} GB"],
        ["梯度分片", "反向得到完整梯度", f"{P_LOCAL/DP/1e9:.3f} B", "FP32，4 字节"],
        ["优化器", "主权重、动量、方差", "各留 1/256", "FP32，合计 12 字节"],
    ]
    table(s, 0.28, 1.10, 12.75, 2.55, rows, [3.3, 2.7, 3.15, 3.6], 10)
    rows = [
        ["阶段", "集合通信", "数据格式", "单卡通信量", "层次化时间"],
        ["前向，attention 一次", "层次化 AllGather", "FP16，2 字节", f"CSA {gb(AG_ATTN_CSA):.2f} / HCA {gb(AG_ATTN_HCA):.2f} GB", f"{ag_attn_time(AG_ATTN_CSA, BW_IN, BW_OUT)*1e3:.2f} / {ag_attn_time(AG_ATTN_HCA, BW_IN, BW_OUT)*1e3:.2f} ms"],
        ["前向，MoE 一次", "层次化 AllGather", "FP16，2 字节", f"{gb(AG_MOE):.2f} GB", f"{AG_MOE_HIER*1e3:.2f} ms"],
        ["前向，61 层合计", "两次层次化 AllGather", "FP16", f"{gb(L*GATHER):.1f} GB", f"{L*(AG_MOE_HIER+AG_ATTN_HIER):.2f} s"],
        ["反向，每层再两次", "层次化 AllGather", "FP16，2 字节", f"attention 与 MoE 各一次", f"{(AG_MOE_HIER+AG_ATTN_HIER)*1e3:.2f} ms"],
        ["反向，61 层合计", "两次层次化 AllGather", "FP16", f"{gb(L*GATHER):.1f} GB", f"{L*(AG_MOE_HIER+AG_ATTN_HIER):.2f} s"],
        ["反向，梯度同步", "层次化 ReduceScatter", "FP32，4 字节", f"{gb(RS):.1f} GB", f"{SYNC_BASE:.2f} s"],
        ["嵌入 / 输出头，各一次", "层次化 AG，RS FP32", "2 字节 / 4 字节", f"AG {gb(AG_EMB):.2f} GB，RS {gb(RS_EMB):.2f} GB", f"AG {AG_EMB_HIER*1e3:.2f} ms"],
    ]
    table(s, 0.28, 3.78, 12.75, 2.35, rows, [2.7, 2.3, 2.3, 3.15, 2.3], 10)
    text(s, 0.32, 6.22, 12.7, 0.72,
         f"每层前向分两次汇聚：attention 权重 CSA {gb(AG_ATTN_CSA):.2f} GB、HCA {gb(AG_ATTN_HCA):.2f} GB；"
         f"MoE 权重 = 本卡专家 {gb(GATHER_EXP):.2f} + 共享专家和路由 {gb(GATHER_SHARE):.2f} = {gb(AG_MOE):.2f} GB。\n"
         f"前向 AllGather 覆盖全部参数，共 {gb(AG_FWD):.1f} GB；反向再汇聚一次，又是 {gb(AG_BWD):.1f} GB，两次都是 FP16。"
         f"ReduceScatter 只在反向做一次，字节 = 参数量 × 4 = {gb(RS):.1f} GB。"
         f"分片状态 = FP16 参数 2 + FP32 梯度 4 + FP32 主权重、动量、方差 12 = 18 字节/参数。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 10, "FSDP 时序：attention 与 MoE 分开汇聚，按各自计算窗口判断掩盖", foot)
    text(s, 0.32, 0.58, 12.7, 0.40,
         f"每层前向、反向各做两次 FP16 AllGather。attention 汇聚与上一层 MoE 重叠，MoE 汇聚与本层 attention 重叠。节点间链路按 {BW_OUT/1e9:.0f} GB/s，同一窗口内并发的通信均分带宽。MoE 汇聚含路由、共享专家和本卡 {EXP} 个专家。",
         12)
    text(s, 0.28, 1.02, 2.15, 0.22, "末段卡前向 HCA", 11, True, NAVY)
    rect(s, 2.50, 1.02, 3.15, 0.24, TEAL)
    text(s, 2.52, 1.03, 3.11, 0.22, f"HCA attention {LAST_ATTN_HCA*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 5.75, 1.02, 2.55, 0.24, TEAL)
    text(s, 5.77, 1.03, 2.51, 0.22, f"MoE {LAST_MOE*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 2.50, 1.30, 1.70, 0.24, GOLD)
    text(s, 2.52, 1.31, 1.66, 0.22, f"MoE AG {AG_MOE_HIER*1e3:.2f}", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 5.75, 1.30, 1.85, 0.24, GOLD)
    text(s, 5.77, 1.31, 1.81, 0.22, f"下层 Attn AG {ag_attn_time(AG_ATTN_CSA, BW_IN, BW_OUT)*1e3:.2f}", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 8.50, 1.02, 4.4, 0.50, "两段都短于对应计算\n末段卡前向可以掩盖", 11, False, INK)
    text(s, 0.28, 1.60, 2.15, 0.22, "末段卡反向 HCA", 11, True, NAVY)
    rect(s, 2.50, 1.60, 2.55, 0.24, TEAL)
    text(s, 2.52, 1.61, 2.51, 0.22, f"MoE 反向 {2*LAST_MOE*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 5.15, 1.60, 3.15, 0.24, TEAL)
    text(s, 5.17, 1.61, 3.11, 0.22, f"HCA attention 反向 {2*LAST_ATTN_HCA*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 2.50, 1.88, 2.40, 0.24, GOLD)
    text(s, 2.52, 1.89, 2.36, 0.22, f"Attn RS+AG {MOE_BWD_NEED_HCA*1e3:.1f}", 10, True, WHITE, PP_ALIGN.CENTER)
    rect(s, 5.15, 1.88, 3.15, 0.24, RED)
    text(s, 5.17, 1.89, 3.11, 0.22, f"MoE 同步+预取 {HCA_BWD_NEED*1e3:.1f} ms", 10, True, WHITE, PP_ALIGN.CENTER)
    text(s, 8.50, 1.60, 4.4, 0.50, f"HCA attention 反向短于 {HCA_BWD_NEED*1e3:.1f} ms\n每层露出 {HCA_BWD_EXPOSE*1e3:.1f} ms", 11, False, INK)
    rows = [
        ["窗口", "末段卡计算", "要重叠的通信", "末段卡"],
        ["前向 attention", f"CSA {LAST_ATTN_CSA*1e3:.1f} / HCA {LAST_ATTN_HCA*1e3:.1f} ms", f"本层 MoE AG {AG_MOE_HIER*1e3:.2f} ms", "可以掩盖" if AG_MOE_HIER <= LAST_ATTN_HCA else f"露出 {(AG_MOE_HIER-LAST_ATTN_HCA)*1e3:.2f} ms"],
        ["前向 MoE", f"{LAST_MOE*1e3:.1f} ms", f"下一层 attention AG {ag_attn_time(AG_ATTN_CSA, BW_IN, BW_OUT)*1e3:.2f} / {ag_attn_time(AG_ATTN_HCA, BW_IN, BW_OUT)*1e3:.2f} ms", "可以掩盖"],
        ["反向 MoE", f"{2*LAST_MOE*1e3:.1f} ms", f"attention RS+AG {MOE_BWD_NEED_CSA*1e3:.1f} / {MOE_BWD_NEED_HCA*1e3:.1f} ms", "可以掩盖"],
        ["反向 CSA attention", f"{2*LAST_ATTN_CSA*1e3:.1f} ms", f"MoE RS+专家归约+预取 {CSA_BWD_NEED*1e3:.1f} ms", "可以掩盖" if CSA_BWD_EXPOSE == 0 else f"露出 {CSA_BWD_EXPOSE*1e3:.1f} ms"],
        ["反向 HCA attention", f"{2*LAST_ATTN_HCA*1e3:.1f} ms", f"MoE RS+专家归约+预取 {HCA_BWD_NEED*1e3:.1f} ms", f"每层露出 {HCA_BWD_EXPOSE*1e3:.1f} ms"],
        ["前端卡前向", f"attention {EARLY_ATTN_CSA*1e3:.1f} ms，MoE {EARLY_MOE*1e3:.1f} ms", f"MoE AG {AG_MOE_HIER*1e3:.2f} ms", "可以掩盖" if AG_MOE_HIER <= EARLY_ATTN_CSA else "该卡等待，不决定集群一步"],
    ]
    table(s, 0.22, 2.24, 12.88, 2.55, rows, [2.35, 3.55, 4.55, 2.43], 10)
    text(s, 0.28, 4.90, 12.75, 1.95,
         f"基线到优化 3 的参数预取按层次化计算：跨超节点取远端分片，超节点内走 D2D 广播。MoE 汇聚 {AG_MOE_HIER*1e3:.2f} ms，不再按整段 {AG_MOE/BW_OUT*1e3:.1f} ms 走参数面。\n"
         f"MoE 反向同步同样层次化，合计 {MOE_SYNC*1e3:.1f} ms。反向窗口里，跨超节点同步和层次化预取的参数面一段并发均分，合计 {HCA_BWD_NEED*1e3:.1f} ms。HCA attention 反向 {2*LAST_ATTN_HCA*1e3:.1f} ms，31 层露出 {EXPOSE_HCA*1e3:.1f} ms。CSA 反向 {2*LAST_ATTN_CSA*1e3:.1f} ms，30 层露出 {EXPOSE_CSA*1e3:.1f} ms。\n"
         f"步首露出 {EXPOSE_START*1e3:.1f} ms，步尾露出 {EXPOSE_END*1e3:.1f} ms。集群一步露出的 FSDP 通信合计 {EXPOSED*1e3:.1f} ms。末层完整权重约 {gb(GATHER+AG_EMB):.2f} GB，放在 24 GB 预留里。\n"
         f"第 1 层 CSA 的 CP 汇聚 {CP_CSA_BASE*1e3:.1f} ms，投影之后才能发出，留在临界路径。其后各层 CP 汇聚放到上一层 MoE {LAST_MOE*1e3:.1f} ms 里，并与下一层 attention 预取共用窗口。EP 每层 {EP_BASE*1e3:.2f} ms，按 {EP_CHUNKS} 段切分，中间段与另一段 MoE 重叠，每层露出首段 Dispatch 和末段 Combine {EP_BASE/EP_CHUNKS*1e3:.2f} ms。反向 EP 同样按 2 段，首段 Combine 反向和末段 Dispatch 反向留在临界路径。前向露出 {FWD_COMM_BASE*1e3:.0f} ms，反向露出 {BWD_COMM_BASE*1e3:.0f} ms。",
         11)

    s = prs.slides.add_slide(blank)
    chrome(s, 11, "口径与假设", foot)
    rows = [
        ["假设", "本次取值", "若改变会怎样"],
        ["MFU", "有用 FLOPs /（3.6 PFLOPS × 末段热卡一步）", "有用 FLOPs 为因果平均、专家均衡"],
        ["HBM 额度", f"{gb(ROOM):.1f} GB = 384 − 状态 {gb(STATE):.2f} − 预留 24", "状态按每参数 18 字节；DP 变小则卸载增加"],
        ["H2D 落点", f"双缓冲 {gb(RELOAD_BUF):.1f} GB，驻留上限 {gb(RESIDENT):.1f} GB", "不留缓冲则取回数据没有 HBM 落点"],
        ["FSDP 临时权重", f"当前单元加预取约 {gb(AG_ATTN_CSA+AG_MOE):.1f} GB，放在 24 GB 预留", "完整权重用完后释放，只留分片"],
        ["全保留", "分数、中间量、投影都保留", f"卸载 {gb(OFF_ALL):.0f} GB，基线 D2D 70% 时 MFU {MFU_ALL*100:.1f}%"],
        ["H2D 上限", f"cache 路径并发均分后 {BW_CACHE_SHARE/1e9:.0f} GB/s", "内存池并发均分后不够 HCA 分数峰值，该档重算"],
        ["峰值窗口", "单层字节 / 该算子反向时间", "反向按前向 2 倍"],
        ["FSDP 精度", "AllGather 用 FP16 参数，ReduceScatter 用 FP32 梯度", "若梯度也按 FP16 同步，RS 字节减半"],
        ["FSDP 次数", "每层前向两次 AG，反向两次 AG，反向再按单元 RS", "前向释放完整权重后，反向必须再汇聚"],
        ["CP/EP 通信", f"末段卡前向露出 {FWD_COMM_BASE*1e3:.0f} ms，反向露出 {BWD_COMM_BASE*1e3:.0f} ms", "前向和反向 EP 都按 2 段；反向 CP 与更前层反向重叠；优化 5 起与梯度同步均分带宽"],
        ["FSDP 掩盖", f"按 attention 与 MoE 窗口分别比较；末段卡露出 {EXPOSED*1e3:.0f} ms", "HCA attention 反向短于 MoE 同步加预取"],
        ["未计入", "Muon、mHC 墙钟、主机下发、尾延迟", "实际 MFU 会低于规划值"],
        ["DRAM 容量", "题目未给上限", f"全保留要求单卡 DRAM 至少 {gb(OFF_ALL):.0f} GB"],
    ]
    table(s, 0.22, 0.68, 12.9, 5.15, rows, [2.2, 5.5, 5.2], 11)
    text(s, 0.38, 6.00, 12.55, 0.85,
         "本材料按 CP=4096、DP=256、EP=512、FSDP、8M 序列计算。模型、并行和集群字段见第 2 至第 4 页。后面几页给出 H2D 受限、参数预取平面、优化叠加和不可掩盖通信。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 12, "一步时间和 HBM 空间的构成", foot)
    text(s, 0.45, 0.68, 6.0, 0.30, f"一步时间 {STEP_ALL:.2f} s", 14, True, NAVY)
    text(s, 6.90, 0.68, 6.0, 0.30, "单卡 HBM 384 GB", 14, True, NAVY)
    pie(
        s, 0.25, 1.00, 6.20, 4.55,
        [
            f"前向 {FWD_TIME:.2f} s",
            f"反向 {BWD_TIME:.2f} s",
            f"露出的 FSDP {EXPOSED*1e3:.0f} ms",
        ],
        [FWD_TIME, BWD_TIME, EXPOSED],
    )
    hbm_route = RESIDENT - (
        ACT["mHC 残差"] + ACT["CSA 压缩 KV"] + ACT["Indexer key"] + ACT["HCA 压缩 KV"]
        + ACT["注意力输出"] + ACT["Q latent"] + ACT["共享专家输入"]
    )
    pie(
        s, 6.70, 1.00, 6.20, 4.55,
        [
            f"训练状态 {gb(STATE):.2f} GB",
            f"预留工作区 24 GB",
            f"H2D 取回缓冲 {gb(RELOAD_BUF):.1f} GB",
            f"残差 {gb(ACT['mHC 残差']):.1f} GB",
            f"压缩 KV 与 key {gb(ACT['CSA 压缩 KV'] + ACT['Indexer key'] + ACT['HCA 压缩 KV']):.1f} GB",
            f"注意力输出等 {gb(ACT['注意力输出'] + ACT['Q latent'] + ACT['共享专家输入']):.1f} GB",
            f"路由专家输入 {gb(hbm_route):.1f} GB",
        ],
        [
            STATE, RESERVE, RELOAD_BUF, ACT["mHC 残差"],
            ACT["CSA 压缩 KV"] + ACT["Indexer key"] + ACT["HCA 压缩 KV"],
            ACT["注意力输出"] + ACT["Q latent"] + ACT["共享专家输入"],
            hbm_route,
        ],
    )
    text(s, 0.38, 5.70, 12.55, 1.15,
         f"一步时间按全保留、不重计算统计：前向 {FWD_TIME/STEP_ALL*100:.1f}%，反向 {BWD_TIME/STEP_ALL*100:.1f}%，露出的 FSDP 通信 {EXPOSED/STEP_ALL*100:.1f}%。\n"
         f"HBM 激活额度 {gb(ROOM):.1f} GB 中，{gb(RELOAD_BUF):.1f} GB 留给 H2D 双缓冲，驻留激活上限 {gb(RESIDENT):.1f} GB。留在卡上的路由专家输入约 {gb(hbm_route):.1f} GB，压缩 KV 与 Indexer key 留在 HBM。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 13, "H2D 按 160 GB/s：选择性重计算的 MFU 摸高", foot)
    text(s, 0.32, 0.62, 12.7, 0.46,
         f"优化 1 的 H2D 有效带宽保持 {BW_H2D/1e9:.0f} GB/s。取回峰值高于这条带宽的激活改为重计算，其余保留。FSDP 参数预取按层次化：跨超节点走参数面，超节点内走 D2D。",
         12)
    rows = [
        ["激活", "取回峰值", f"相对 {BW_H2D/1e9:.0f} GB/s", "本页处理"],
        ["HCA 分数", f"{PEAK_HCA/1e9:.0f} GB/s", "高于上限", "重计算"],
        ["MoE 中间量", f"{PEAK_MOE_MID/1e9:.0f} GB/s", "高于上限", "重计算"],
        ["Indexer 分数", f"{PEAK_IDX/1e9:.0f} GB/s", "低于上限", "保留并卸载"],
        ["路由专家输入", f"{PEAK_ROUTE/1e9:.0f} GB/s", "低于上限", "保留并卸载"],
        ["CSA 分数、投影、压缩 KV", f"均低于 {BW_H2D/1e9:.0f} GB/s", "低于上限", "保留"],
    ]
    table(s, 0.28, 1.16, 12.75, 2.45, rows, [3.3, 2.5, 3.2, 3.75], 11)
    rows = [
        ["项目", "全部重计算", "H2D 160 GB/s 选择性重计算", "cache 路径全保留"],
        ["重计算内容", "除残差外全部重算", "HCA 分数、MoE 中间量", "无"],
        ["重计算时间", f"{TIME_FULL:.2f} s", f"{TIME_H2D:.2f} s", "0"],
        ["一步时间", f"{STEP_BASE:.2f} s", f"{STEP_OPT1:.2f} s", f"{STEP_OPT2:.2f} s"],
        ["规划 MFU", f"{MFU_BASE*100:.1f}%", f"{MFU_OPT1*100:.1f}%", f"{MFU_OPT2*100:.1f}%"],
        ["相对全部重计算", "基线", f"+{(MFU_OPT1-MFU_BASE)*100:.1f} 个百分点", f"+{(MFU_OPT2-MFU_BASE)*100:.1f} 个百分点"],
    ]
    table(s, 0.28, 3.76, 12.75, 2.15, rows, [2.4, 3.2, 4.15, 3.0], 11)
    text(s, 0.32, 6.05, 12.7, 0.85,
         f"选择性重计算时间 = HCA 分数重算 {T_HCA:.2f} s + MoE 中间量重算 {T_MOE:.2f} s + 重算 MoE 时再次露出的 EP 通信 {EP_FWD_BASE*1e3:.0f} ms，合计 {TIME_H2D:.2f} s。"
         f"保留激活 {gb(KEEP_H2D):.0f} GB，HBM 放不下的部分卸载到外部存储。\n"
         f"在 160 GB/s 限制下，选择性重计算把 MFU 从全部重计算的 {MFU_BASE*100:.1f}% 提到 {MFU_OPT1*100:.1f}%。"
         f"cache 路径并发均分后仍高于峰值 {PEAK_HCA/1e9:.0f} GB/s，全保留可到 {MFU_OPT2*100:.1f}%。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 14, f"FSDP 参数预取：参数面 {BW_OUT/1e9:.0f} GB/s 与总线平面 {BW_D2D80/1e9:.0f} GB/s", foot)
    text(s, 0.32, 0.62, 12.7, 0.50,
         f"参数面按节点间 200 GB/s、效率 70%，有效 {BW_OUT/1e9:.0f} GB/s。总线平面按节点内 D2D 3600 GB/s、效率 80%，有效 {BW_D2D80/1e9:.0f} GB/s。全保留时激活取回与集合通信并发，D2D 均分后 {BW_CACHE_FSDP/1e9:.0f} GB/s。梯度同步做层次化。这里只改前向、反向的参数预取带宽。",
         12)
    rows = [
        ["项目", "层次化预取", "总线平面预取"],
        ["有效带宽", f"参数面 {BW_OUT/1e9:.0f} GB/s，D2D 均分后 {BW_CACHE_FSDP/1e9:.0f} GB/s", f"D2D 均分后 {BW_CACHE_FSDP/1e9:.0f} GB/s"],
        ["MoE 参数汇聚", f"{gb(AG_MOE):.2f} GB，层次化 {ag_moe_time(BW_CACHE_FSDP, BW_OUT)*1e3:.2f} ms", f"{gb(AG_MOE):.2f} GB，{AG_MOE/BW_CACHE_FSDP*1e3:.2f} ms"],
        ["CSA attention 汇聚", f"{gb(AG_ATTN_CSA):.2f} GB，层次化 {ag_attn_time(AG_ATTN_CSA, BW_CACHE_FSDP, BW_OUT)*1e3:.2f} ms", f"{gb(AG_ATTN_CSA):.2f} GB，{AG_ATTN_CSA/BW_CACHE_FSDP*1e3:.2f} ms"],
        ["末段卡前向", "MoE 汇聚可被 HCA attention 盖住", "汇聚不到 2 ms，前向可盖住"],
        ["反向 attention 窗口", "同步与预取的参数面一段并发均分", "预取改走 D2D，参数面只剩同步"],
        ["一步露出的 FSDP 通信", f"{EXPOSED_CACHE*1e3:.0f} ms", f"{EXPOSED_BUS*1e3:.0f} ms"],
        ["全保留不重算 MFU", f"{MFU_OPT2*100:.1f}%", f"{MFU_OPT3*100:.1f}%"],
        ["全部重计算 MFU", f"{MFU_CACHE_FULL*100:.1f}%", f"{MFU_BUS_FULL*100:.1f}%"],
    ]
    table(s, 0.28, 1.22, 12.75, 4.15, rows, [3.3, 4.7, 4.75], 11)
    text(s, 0.32, 5.55, 12.7, 1.30,
         f"层次化预取的 MoE 汇聚 {ag_moe_time(BW_CACHE_FSDP, BW_OUT)*1e3:.2f} ms，其中参数面只取远端分片 {moe_ag_scale_out_bytes()/1e9:.2f} GB。总线平面把整段预取放到 D2D，均分后 MoE 汇聚 {AG_MOE/BW_CACHE_FSDP*1e3:.2f} ms。\n"
         f"全保留不重算时，层次化路径上参数面同步 {sync_param_bytes()/BW_OUT*1e3:.1f} ms 与远端分片并发均分，一步露出 {EXPOSED_CACHE*1e3:.0f} ms，MFU {MFU_OPT2*100:.1f}%。改走总线平面后，参数面不再和预取均分，露出 {EXPOSED_BUS*1e3:.0f} ms，MFU {MFU_OPT3*100:.1f}%，增加 {(MFU_OPT3-MFU_OPT2)*100:.1f} 个百分点。\n"
         "前向在两种平面上都能盖住。总线平面减少的是反向窗口里参数面的并发占用。梯度同步里，超节点内一段走 D2D，跨超节点一段走参数面。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 15, "优化叠加：重计算、卸载、预取和梯度同步", foot)
    rows = [
        ["阶段", "做法", "一步时间", "MFU", "相对上一档", "训练时长"],
        ["基线", "全部重计算，参数面和 D2D 效率 70%，并发均分", f"{STEP_BASE:.2f} s", f"{MFU_BASE*100:.1f}%", "—", f"{train_days(STEP_BASE):.1f} 天"],
        ["优化 1", "H2D 160 GB/s，只重算超带宽的激活", f"{STEP_OPT1:.2f} s", f"{MFU_OPT1*100:.1f}%", f"+{(MFU_OPT1-MFU_BASE)*100:.1f}", f"{train_days(STEP_OPT1):.1f} 天"],
        ["优化 2", f"在网 cache + L1.5，D2D 效率 80%，并发均分后 {BW_CACHE_SHARE/1e9:.0f} GB/s", f"{STEP_OPT2:.2f} s", f"{MFU_OPT2*100:.1f}%", f"+{(MFU_OPT2-MFU_OPT1)*100:.1f}", f"{train_days(STEP_OPT2):.1f} 天"],
        ["优化 3", f"激活卸载到内存池，带宽 D2D/8、效率 70%，并发均分后 {BW_POOL_SHARE/1e9:.0f} GB/s", f"{STEP_POOL:.2f} s", f"{MFU_POOL*100:.1f}%", f"{(MFU_POOL-MFU_OPT2)*100:+.1f}", f"{train_days(STEP_POOL):.1f} 天"],
        ["优化 4", f"FSDP 参数预取改走 D2D，并发均分后 {BW_CACHE_FSDP/1e9:.0f} GB/s", f"{STEP_OPT3:.2f} s", f"{MFU_OPT3*100:.1f}%", f"+{(MFU_OPT3-MFU_POOL)*100:.1f}", f"{train_days(STEP_OPT3):.1f} 天"],
        ["优化 5", "用后续层反向计算掩盖梯度同步", f"{STEP_OPT4:.2f} s", f"{MFU_OPT4*100:.1f}%", f"+{(MFU_OPT4-MFU_OPT3)*100:.1f}", f"{train_days(STEP_OPT4):.1f} 天"],
        ["优化 6", "参数面梯度同步按 200 GB/s × 95%", f"{STEP_OPT5:.2f} s", f"{MFU_OPT5*100:.1f}%", f"+{(MFU_OPT5-MFU_OPT4)*100:.1f}", f"{train_days(STEP_OPT5):.1f} 天"],
        ["优化 7", "在优化 6 上把参数面降为 200 GB/s × 50%", f"{STEP_OPT7:.2f} s", f"{MFU_OPT7*100:.1f}%", f"{(MFU_OPT7-MFU_OPT5)*100:+.1f}", f"{train_days(STEP_OPT7):.1f} 天"],
    ]
    table(s, 0.18, 0.58, 12.96, 3.42, rows, [1.05, 5.55, 1.35, 1.15, 1.45, 1.41], 8)
    text(s, 0.32, 4.06, 12.7, 2.85,
         f"基线：参数面 200 GB/s × 70% = {BW_OUT/1e9:.0f} GB/s，D2D 3600 GB/s × 70% = {BW_IN/1e9:.0f} GB/s。同一窗口内并发通信均分该平面带宽。一步时间计入末段卡露出的 EP 和 CP：CP 在上一层 MoE 预取，EP 按 2 段与计算重叠。\n"
         f"优化 2：cache 路径并发均分后 {BW_CACHE_SHARE/1e9:.0f} GB/s，高于 HCA 分数峰值 {PEAK_HCA/1e9:.0f} GB/s，激活全保留。\n"
         f"优化 3：内存池 3600 GB/s / 8 × 70% = {BW_POOL/1e9:.0f} GB/s，并发均分后 {BW_POOL_SHARE/1e9:.0f} GB/s，低于 HCA 分数和 MoE 中间量峰值，这两项重算。集合通信侧 D2D 均分后 {BW_POOL_FSDP/1e9:.0f} GB/s。\n"
         f"优化 5：梯度同步铺在整段反向里。同步独占带宽时间 {SYNC_160:.2f} s，反向 CP/EP 加反向参数汇聚的链路占用 {SYNC_TRAFFIC_OPT5:.2f} s，争抢后同步完成 {SYNC_DONE_OPT5:.2f} s。反向墙钟 {BWD_COMPUTE+BWD_COMM_OPT5:.2f} s，尾部 {TAIL_OPT4*1e3:.0f} ms。反向 CP/EP 露出按均分带宽计，为 {BWD_COMM_OPT5*1e3:.0f} ms。\n"
         f"优化 6：参数面 200 GB/s × 95% = {BW_CM/1e9:.0f} GB/s，同步独占时间 {SYNC_190:.2f} s，加上反向链路占用后完成 {SYNC_DONE_OPT6:.2f} s，反向墙钟 {BWD_COMPUTE+BWD_COMM_OPT6:.2f} s，尾部 {TAIL_OPT5*1e3:.0f} ms。\n"
         f"优化 7：参数面 200 GB/s × 50% = {BW_PARAM_HALF/1e9:.0f} GB/s。同步独占 {SYNC_HALF:.2f} s，加上反向链路 {SYNC_TRAFFIC_OPT7:.2f} s 后完成 {SYNC_DONE_OPT7:.2f} s，反向墙钟 {BWD_COMPUTE+BWD_COMM_OPT7:.2f} s，尾部 {TAIL_OPT7*1e3:.0f} ms。MFU {MFU_OPT7*100:.1f}%，相对优化 6 变化 {(MFU_OPT7-MFU_OPT5)*100:+.1f} 个百分点。\n"
         f"训练时长按 534T token 计算。一步 token = DP × 8M = {TOKENS_PER_STEP/1e9:.3f}B，步数 = 534T / 一步 token = {TRAIN_STEPS/1e3:.1f} 千步，训练时长 = 步数 × 一步时间。",
         11)

    def exposed_parts(bw_d2d, ag_on_d2d):
        return fsdp_breakdown(BW_OUT, bw_d2d, ag_on_d2d)["parts"]

    start_bus = AG_EMB / BW_CACHE_FSDP + max(0.0, AG_ATTN_CSA / BW_CACHE_FSDP - T_EMBED_FWD)

    def with_cp_ep(parts, fwd_comm, bwd_comm):
        merged = dict(parts)
        merged["前向 CP/EP"] = fwd_comm
        merged["反向 CP/EP"] = bwd_comm
        return merged

    def with_recompute(parts, extra_comm):
        merged = dict(parts)
        if extra_comm > 0:
            merged["重计算通信"] = extra_comm
        return merged

    stages = [
        ("基线", STEP_BASE, with_recompute(with_cp_ep(exposed_parts(BW_IN, False), FWD_COMM_BASE, BWD_COMM_BASE), RECOMP_BASE)),
        ("优化1", STEP_OPT1, with_recompute(with_cp_ep(exposed_parts(BW_IN, False), FWD_COMM_BASE, BWD_COMM_BASE), RECOMP_OPT1)),
        ("优化2", STEP_OPT2, with_cp_ep(exposed_parts(BW_CACHE_FSDP, False), FWD_COMM_CACHE, BWD_COMM_CACHE)),
        ("优化3", STEP_POOL, with_recompute(with_cp_ep(exposed_parts(BW_POOL_FSDP, False), FWD_COMM_POOL, BWD_COMM_POOL), RECOMP_POOL)),
        ("优化4", STEP_OPT3, with_cp_ep(exposed_parts(BW_CACHE_FSDP, True), FWD_COMM_BUS, BWD_COMM_BUS)),
        ("优化5", STEP_OPT4, {"前向 CP/EP": FWD_COMM_BUS, "反向 CP/EP": BWD_COMM_OPT5, "同步尾部": TAIL_OPT4, "步首汇聚": start_bus}),
        ("优化6", STEP_OPT5, {"前向 CP/EP": FWD_COMM_OPT6, "反向 CP/EP": BWD_COMM_OPT6, "同步尾部": TAIL_OPT5, "步首汇聚": start_bus}),
        ("优化7", STEP_OPT7, {"前向 CP/EP": FWD_COMM_OPT7, "反向 CP/EP": BWD_COMM_OPT7, "同步尾部": TAIL_OPT7, "步首汇聚": start_bus}),
    ]

    s = prs.slides.add_slide(blank)
    chrome(s, 16, "基线和各档优化后，不可掩盖通信占一步的比例", foot)
    rows = [["阶段", "一步时间", "不可掩盖通信", "占一步", "MFU"]]
    for name, step, parts in stages:
        exposed = sum(parts.values())
        mfu = MODEL / (PEAK * step)
        rows.append([name, f"{step:.2f} s", f"{exposed*1e3:.0f} ms", f"{exposed/step*100:.1f}%", f"{mfu*100:.1f}%"])
    table(s, 0.22, 0.56, 12.88, 1.88, rows, [1.8, 2.4, 3.2, 2.6, 2.88], 8)
    how = [
        ["这一项", "怎么算", "基线"],
        ["HCA 反向未盖住", f"窗口 {2*LAST_ATTN_HCA*1e3:.1f} ms，同步加预取 {HCA_BWD_NEED*1e3:.1f} ms，差额乘 31 层", f"{EXPOSE_HCA*1e3:.0f} ms"],
        ["CSA 反向未盖住", f"窗口 {2*LAST_ATTN_CSA*1e3:.1f} ms，同步加预取 {CSA_BWD_NEED*1e3:.1f} ms，差额乘 30 层", f"{EXPOSE_CSA*1e3:.0f} ms"],
        ["步首参数汇聚", "嵌入权重汇聚，加上第 1 层 attention 汇聚超出嵌入前向的部分", f"{EXPOSE_START*1e3:.0f} ms"],
        ["步尾梯度同步", "第 1 层 attention 同步超出嵌入反向的部分，加上嵌入梯度同步", f"{EXPOSE_END*1e3:.0f} ms"],
        ["前向 CP/EP", f"第 1 层 CP 汇聚 {CP_CSA_BASE*1e3:.1f} ms，加每层 EP 首尾两段。MoE 窗口内 EP 中间段、下一层 CP 和 attention 汇聚共用带宽，基线 CSA 窗口 {cp_gather_shared(CSA_KV_BYTES, False, BW_IN, BW_OUT, False, ep_middle_bytes())*1e3:.1f} ms，短于 MoE {LAST_MOE*1e3:.1f} ms", f"{FWD_COMM_BASE*1e3:.0f} ms"],
        ["反向 CP/EP", "每层 EP 首尾两段；attention 窗口溢出期间与梯度同步均分带宽；第 1 层 CP 超出嵌入反向的部分", f"{BWD_COMM_BASE*1e3:.0f} ms"],
        ["重计算再通信", "全重计算再做一遍前向 CP/EP；只重算 MoE 时再做一遍前向 EP", f"{RECOMP_BASE*1e3:.0f} ms"],
        ["优化 5 同步尾部", f"同步独占 {SYNC_160:.2f} s + 反向 CP/EP 和参数汇聚 {SYNC_TRAFFIC_OPT5:.2f} s = {SYNC_DONE_OPT5:.2f} s，反向墙钟 {BWD_COMPUTE+BWD_COMM_OPT5:.2f} s，超出部分", f"{TAIL_OPT4*1e3:.0f} ms"],
        ["优化 7 同步尾部", f"参数面 100 GB/s。同步独占 {SYNC_HALF:.2f} s + 反向链路 {SYNC_TRAFFIC_OPT7:.2f} s = {SYNC_DONE_OPT7:.2f} s，反向墙钟 {BWD_COMPUTE+BWD_COMM_OPT7:.2f} s，超出部分", f"{TAIL_OPT7*1e3:.0f} ms"],
    ]
    table(s, 0.18, 2.48, 12.96, 2.18, how, [2.15, 8.55, 2.26], 8)

    def ms(parts, *keys):
        return sum(parts.get(key, 0.0) for key in keys) * 1e3

    detail = [["阶段", "HCA 反向\n未盖住", "CSA 反向\n未盖住", "步首\n参数汇聚", "步尾\n梯度同步", "前向\nCP/EP", "反向\nCP/EP", "重计算\n再通信", "同步\n尾部", "合计"]]
    for name, step, parts in stages:
        total = sum(parts.values()) * 1e3
        fwd_cp = parts.get("前向 CP/EP", 0.0)
        bwd_cp = parts.get("反向 CP/EP", 0.0)
        detail.append([
            name,
            f"{ms(parts, 'HCA 反向窗口'):.0f}",
            f"{ms(parts, 'CSA 反向窗口'):.0f}",
            f"{ms(parts, '步首汇聚'):.0f}",
            f"{ms(parts, '步尾同步'):.0f}",
            f"{fwd_cp*1e3:.0f}",
            f"{bwd_cp*1e3:.0f}",
            f"{ms(parts, '重计算通信'):.0f}",
            f"{ms(parts, '同步尾部'):.0f}",
            f"{total:.0f}",
        ])
    table(s, 0.12, 4.72, 13.08, 2.22, detail, [1.05, 1.35, 1.35, 1.15, 1.20, 1.05, 1.05, 1.20, 1.05, 1.63], 7)

    s = prs.slides.add_slide(blank)
    chrome(s, 17, f"峰值反向之后，FSDP 训练状态留 {gb(FSDP_STATE_CAP):.2f} GB，专家分片预留 {gb(EXPERT_FSDP_RESERVE):.2f} GB", foot)
    card(s, 0.28, 0.66, 4.20, 1.42, "原则 1  按峰值分配",
         "容量由同时存活的数据决定。\n峰值在末段卡 HCA attention 反向。\n前向、MoE 反向都低于这一拍。")
    card(s, 4.58, 0.66, 4.20, 1.42, "原则 2  先留落点",
         "无重计算先留驻留、消费、预取。\n激活梯度、CP 汇聚和 FSDP 工作区一起留。\n提前 AG 的完整权重放在 24 GB 预留里。",
         GOLD_BG, GOLD)
    card(s, 8.88, 0.66, 4.16, 1.42, "原则 3  剩余给 FSDP",
         f"384 − 峰值 {gb(HBM_PEAK):.2f} = {gb(FSDP_STATE_CAP):.2f} GB。\n稠密切到超节点内 2048 卡，占 {gb(DENSE_STATE):.2f} GB。\n专家分片预留 {gb(EXPERT_FSDP_RESERVE):.2f} GB。",
         BLUE_BG, NAVY)
    rows = [
        ["HCA attention 反向同时占用", "容量", "落地位置"],
        ["优先驻留激活", f"{gb(HBM_PRIORITY):.2f} GB", "残差、压缩 KV、Indexer key、注意力输出、Q latent、共享专家输入"],
        ["本层 HCA 消费缓冲", f"{gb(HCA_ATTN_OFF):.2f} GB", "HCA 分数及本层投影，反向正在使用"],
        ["上一层整层预取", f"{gb(HCA_LAYER_OFF):.2f} GB", "下一层反向开始前取回，含 HCA 分数和 MoE 中间量"],
        ["激活梯度，含 dScore", f"{gb(HCA_BWD_GRAD):.2f} GB", "分数按完整张量保存，梯度按同样形状预留"],
        ["FSDP 工作区", "24.00 GB", "当前完整权重、预取权重、FP32 梯度和未完成的 MoE 同步"],
        ["CP 汇聚缓冲", f"{gb(CP_BYTES):.2f} GB", "压缩 KV 与 Indexer key 的跨卡汇聚落点"],
        ["峰值合计", f"{gb(HBM_PEAK):.2f} GB", f"训练状态上限 {gb(FSDP_STATE_CAP):.2f} GB"],
    ]
    table(s, 0.28, 2.20, 12.76, 3.15, rows, [3.15, 1.70, 7.91], 10)
    rows = [
        ["落地", "分片组", "训练状态", "通信范围", "相对上限"],
        ["稠密参数", "2048", f"{gb(DENSE_STATE):.2f} GB", "同一超节点内的 CP 卡", "先从状态上限扣除"],
        ["路由专家", "32", f"{gb(EXPERT_STATE_32):.2f} GB", "4 个 DP 副本，同一专家的持有卡", f"落在 {gb(EXPERT_FSDP_RESERVE):.2f} GB 内，余 {gb(FSDP_STATE_CAP-FSDP_STATE_32):.2f} GB"],
        ["路由专家对照", "16", f"{gb(EXPERT_STATE_16):.2f} GB", "2 个 DP 副本", f"超出 {gb(DENSE_STATE+EXPERT_STATE_16-FSDP_STATE_CAP):.2f} GB，不采用"],
    ]
    table(s, 0.28, 5.46, 12.76, 1.48, rows, [1.70, 1.15, 1.55, 4.15, 4.21], 10)

    s = prs.slides.add_slide(blank)
    chrome(s, 18, "基线和优化 6 的一步时间构成", foot)
    base_fsdp = fsdp_breakdown(BW_OUT, BW_IN, False)["parts"]
    base_parts = [
        ("前向计算", FWD_COMPUTE),
        ("反向计算", BWD_COMPUTE),
        ("重计算", FWD_COMPUTE),
        ("HCA 反向未盖住", base_fsdp["HCA 反向窗口"]),
        ("CSA 反向未盖住", base_fsdp["CSA 反向窗口"]),
        ("反向 CP/EP", BWD_COMM_BASE),
        ("前向 CP/EP", FWD_COMM_BASE),
        ("重计算通信", RECOMP_BASE),
        ("步首汇聚", base_fsdp["步首汇聚"]),
        ("步尾同步", base_fsdp["步尾同步"]),
    ]
    opt6_parts = [
        ("前向计算", FWD_COMPUTE),
        ("反向计算", BWD_COMPUTE),
        ("反向 CP/EP", BWD_COMM_OPT6),
        ("前向 CP/EP", FWD_COMM_OPT6),
        ("步首汇聚", start_bus),
        ("同步尾部", TAIL_OPT5),
    ]
    text(s, 0.32, 0.62, 6.2, 0.28, f"基线一步 {STEP_BASE:.2f} s，MFU {MFU_BASE*100:.1f}%，训练 {train_days(STEP_BASE):.1f} 天", 12, True, NAVY)
    text(s, 6.90, 0.62, 6.1, 0.28, f"优化 6 一步 {STEP_OPT5:.2f} s，MFU {MFU_OPT5*100:.1f}%，训练 {train_days(STEP_OPT5):.1f} 天", 12, True, NAVY)
    pie(s, 0.15, 0.90, 6.30, 3.15, [k for k, v in base_parts if v / STEP_BASE >= 0.005], [v for k, v in base_parts if v / STEP_BASE >= 0.005], legend=True)
    pie(s, 6.85, 0.90, 6.30, 3.15, [k for k, v in opt6_parts if v / STEP_OPT5 >= 0.005], [v for k, v in opt6_parts if v / STEP_OPT5 >= 0.005], legend=True)

    def part_rows(parts, step):
        rows = [["部分", "时间", "占比"]]
        for name, value in parts:
            rows.append([name, f"{value:.3f} s", f"{value/step*100:.1f}%"])
        rows.append(["合计", f"{step:.3f} s", "100%"])
        return rows

    table(s, 0.28, 4.10, 6.20, 2.55, part_rows(base_parts, STEP_BASE), [2.50, 1.80, 1.90], 8)
    table(s, 6.85, 4.10, 6.20, 2.20, part_rows(opt6_parts, STEP_OPT5), [2.50, 1.80, 1.90], 8)
    text(s, 0.32, 6.68, 12.7, 0.32,
         f"基线一步 = 前向 + 反向 + 重计算 + 露出通信。优化 6 不重计算，梯度同步尾部为 {TAIL_OPT5*1e3:.0f} ms。训练时长按 534T token、一步 {TOKENS_PER_STEP/1e9:.3f}B token 计算。",
         11)

    prs.save(OUT)
    print(f"saved {OUT}")
    print(f"ROOM {gb(ROOM):.1f} RESIDENT {gb(RESIDENT):.1f} BUF {gb(RELOAD_BUF):.1f} TOTAL {gb(TOTAL_ACT):.1f} OFF {gb(OFF_ALL):.1f} AVG {AVG_ALL/1e9:.1f} MFU {MFU_ALL*100:.2f}")
    print(f"STATE {gb(STATE):.2f} AG {gb(GATHER):.2f} RS {gb(RS):.1f} EXPOSE {EXPOSED*1e3:.1f} STEP {STEP_ALL:.3f} SEL {MFU_SEL*100:.2f} FULL {MFU_FULL*100:.2f}")
    print(f"HCA_EXPOSE {HCA_BWD_EXPOSE*1e3:.2f} x{N_HCA} CSA_EXPOSE {CSA_BWD_EXPOSE*1e3:.2f} MOE_EXPOSE {MOE_BWD_EXPOSE*1e3:.2f} START {EXPOSE_START*1e3:.1f} END {EXPOSE_END*1e3:.1f}")
    print(f"FWD hide attn {AG_MOE_HIER:.4f} < HCA {LAST_ATTN_HCA:.4f} moe {ag_attn_time(AG_ATTN_CSA, BW_IN, BW_OUT):.4f} < {LAST_MOE:.4f}")
    print(f"SYNC_BASE {SYNC_BASE:.3f} EXPOSED_CACHE {EXPOSED_CACHE*1e3:.1f} EXPOSED_POOL {EXPOSED_POOL*1e3:.1f} EXPOSED_BUS {EXPOSED_BUS*1e3:.1f}")
    print(f"STACK base {MFU_BASE*100:.2f} opt1 {MFU_OPT1*100:.2f} opt2 {MFU_OPT2*100:.2f} pool {MFU_POOL*100:.2f} opt4 {MFU_OPT3*100:.2f} opt5 {MFU_OPT4*100:.2f}")
    print(f"BWD moe need {MOE_BWD_NEED_HCA*1e3:.1f} window {2*LAST_MOE*1e3:.1f} hca need {HCA_BWD_NEED*1e3:.1f} window {2*LAST_ATTN_HCA*1e3:.1f}")
    print(f"OPT4 step {STEP_OPT4:.3f} MFU {MFU_OPT4*100:.2f} sync {SYNC_160:.3f} tail {TAIL_OPT4*1e3:.1f}")
    print(f"OPT5 step {STEP_OPT5:.3f} MFU {MFU_OPT5*100:.2f} sync {SYNC_190:.3f} tail {TAIL_OPT5*1e3:.1f}")
    print(f"OPT7 step {STEP_OPT7:.3f} MFU {MFU_OPT7*100:.2f} sync {SYNC_HALF:.3f} tail {TAIL_OPT7*1e3:.1f} done {SYNC_DONE_OPT7:.3f}")
    print(f"CP_EP fwd {FWD_COMM_BASE*1e3:.1f} bwd {BWD_COMM_BASE*1e3:.1f} ep {EP_BASE*1e3:.2f} ep_fwd {EP_FWD_BASE*1e3:.1f} csa {CP_CSA_BASE*1e3:.2f} hca {CP_HCA_BASE*1e3:.2f}")
    print(f"CACHE cp_ep {FWD_COMM_CACHE*1e3:.1f}+{BWD_COMM_CACHE*1e3:.1f} BUS {FWD_COMM_BUS*1e3:.1f}+{BWD_COMM_BUS*1e3:.1f} POOL {FWD_COMM_POOL*1e3:.1f}+{BWD_COMM_POOL*1e3:.1f}")
    print(f"HBM_PEAK {gb(HBM_PEAK):.2f} STATE_CAP {gb(FSDP_STATE_CAP):.2f} EXPERT_RESERVE {gb(EXPERT_FSDP_RESERVE):.2f} STATE32 {gb(FSDP_STATE_32):.2f}")


if __name__ == "__main__":
    build()

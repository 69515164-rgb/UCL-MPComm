#!/usr/bin/env python3
"""Selective-recompute training deck for the given DeepSeek-style MoE."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "ds-moe-selective-recompute.pptx"
LOGO = ROOT / "assets" / "huawei-logo.png"
FONT = "Microsoft YaHei"
INK = "181C23"
RED = "C7000B"
NAVY = "344659"
WHITE = "FFFFFF"
MUTED = "5C6570"
LINE = "D5DCE3"
ZEBRA = "F4F6F8"
PALE = "F8EEEE"
TEAL = "0E7A76"
TEAL_BG = "E7F4F3"
GOLD = "7A541C"
GOLD_BG = "F8F1E4"

# Model and cluster. 8M = 2^23 so CP=1024 divides the sequence evenly.
S = 8 * 1024 * 1024
CP = DP = EP = 1024
WORLD = 1_048_576
L = 61
N_CSA, N_HCA = 30, 31
H = 12288
HEADS = 192
HD = 512
Q_LORA = 2688
O_GROUPS = 16
O_LORA = 1792
IDX_H, IDX_D, TOPK_IDX = 64, 128, 1024
WIN = 128
E, TOPK, INTER = 4096, 74, 4352
VOCAB = 129280
HC = 4
PEAK = 6e15
HBM = 388e9
BW_IN = 448 * 8 * 1e9
BW_OUT = 448e9
ETA_GEMM = 0.55
ETA_ATTN = 0.40
ETA_BW = 0.70
B = 2

T = S // CP
EXP_CARD = E // EP
RT = S * TOPK // EP


def gb(x):
    return x / 1e9


def gemm(tokens, inn, out):
    return 2 * tokens * inn * out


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
P_ROUTED = L * E * 3 * H * INTER
P_EMBED = 2 * VOCAB * H
P_TOTAL = P_ATTN + P_ROUTER + P_SHARED + P_ROUTED + P_EMBED
P_CARD_BF16 = (P_ATTN + P_ROUTER + P_SHARED + L * EXP_CARD * 3 * H * INTER + P_EMBED) * 2
P_CARD_MIX = (P_ATTN + P_ROUTER + P_SHARED + P_EMBED) * 1 + (L * EXP_CARD * 3 * H * INTER) * 0.5
# FP8/FP4 weights, ZeRO-2 shards BF16 grads and Muon momentum across DP.
STATE = P_CARD_MIX + 2 * (P_CARD_BF16 / DP)
RESERVE = 24e9
ACT_ROOM = HBM - STATE - RESERVE

RES = HC * T * H * B
ATTN_OUT = T * HEADS * HD * B
LSE = T * HEADS * 4
Q_LAT = T * Q_LORA * B
Q_UP = T * HEADS * HD * B
WIN_KV = T * HD * B
O_LAT = T * O_GROUPS * O_LORA * B
RMS = 2 * T * H * B
CSA_KV = (S // 4) * HD * B
IDX_K = (S // 4) * IDX_D * B
IDX_Q = T * IDX_H * IDX_D * B
TOPK_ID = T * TOPK_IDX * 4
HCA_KV = (S // 128) * HD * B
ROUTE_ID = T * TOPK * 4
SH_IN = T * H * B
RT_IN = RT * H * B
RT_GU = RT * 2 * INTER * B
RT_ACT = RT * INTER * B
RT_OUT = RT * H * B
IDX_SCORE = T * (S // 4) // 2 * B
CSA_SCORE = T * (TOPK_IDX + WIN) * HEADS * B
HCA_SCORE = T * (S // 128 + WIN) * HEADS * B

KEEP_CSA = RES + ATTN_OUT + LSE + Q_LAT + WIN_KV + CSA_KV + IDX_K + TOPK_ID + ROUTE_ID + SH_IN + RT_IN
KEEP_HCA = RES + ATTN_OUT + LSE + Q_LAT + WIN_KV + HCA_KV + ROUTE_ID + SH_IN + RT_IN
KEEP = N_CSA * KEEP_CSA + N_HCA * KEEP_HCA
OFFLOAD = KEEP - ACT_ROOM

FWD_Q = gemm(T, H, Q_LORA) + gemm(T, Q_LORA, HEADS * HD)
FWD_WKV = gemm(T, H, HD)
FWD_O = gemm(T, HEADS * HD, O_LORA) + gemm(T, O_GROUPS * O_LORA, H)
FWD_COMP_CSA = 2 * gemm(T, H, 2 * HD)
FWD_COMP_HCA = 2 * gemm(T, H, HD)
FWD_IDX_PROJ = gemm(T, Q_LORA, IDX_H * IDX_D) + gemm(T, H, IDX_H) + 2 * gemm(T, H, 2 * IDX_D)
FWD_IDX_SCORE = 2 * T * ((S // 4) / 2) * IDX_H * IDX_D
FWD_CSA_CORE = 4 * T * (TOPK_IDX + WIN) * HEADS * HD
FWD_HCA_CORE = 4 * T * (S // 128 + WIN) * HEADS * HD
FWD_ROUTER = gemm(T, H, E)
FWD_SHARED = 6 * T * H * INTER
FWD_ROUTED = 6 * RT * H * INTER
FWD_CSA = FWD_Q + FWD_WKV + FWD_O + FWD_COMP_CSA + FWD_IDX_PROJ + FWD_IDX_SCORE + FWD_CSA_CORE + FWD_ROUTER + FWD_SHARED + FWD_ROUTED
FWD_HCA = FWD_Q + FWD_WKV + FWD_O + FWD_COMP_HCA + FWD_HCA_CORE + FWD_ROUTER + FWD_SHARED + FWD_ROUTED
FWD = N_CSA * FWD_CSA + N_HCA * FWD_HCA + gemm(T, H, VOCAB)
ATTN_FLOPS = N_CSA * (FWD_IDX_SCORE + FWD_CSA_CORE) + N_HCA * FWD_HCA_CORE
GEMM_FLOPS = FWD - ATTN_FLOPS


def t_gemm(flops):
    return flops / (PEAK * ETA_GEMM)


def t_attn(flops):
    return flops / (PEAK * ETA_ATTN)


FWD_TIME = t_gemm(GEMM_FLOPS) + t_attn(ATTN_FLOPS)
BWD_TIME = 2 * FWD_TIME
EP_FWD = L * (T * TOPK * H * 1 + T * TOPK * H * 2)
CP_FWD = N_CSA * ((S // 4) * HD * B + (S // 4) * IDX_D * B) + N_HCA * ((S // 128) * HD * B)
DP_BYTES = 2 * P_CARD_BF16 * (DP - 1) / DP
COMM_EXPOSED = 0.5 * 2 * (EP_FWD + CP_FWD) / (BW_IN * ETA_BW) + DP_BYTES / (BW_OUT * ETA_BW)
MODEL_FLOPS = 3 * FWD

REC_QUP = L * gemm(T, Q_LORA, HEADS * HD)
REC_IDX = N_CSA * (FWD_IDX_PROJ + FWD_IDX_SCORE)
REC_CSA = N_CSA * FWD_CSA_CORE
REC_HCA = N_HCA * FWD_HCA_CORE
REC_MOE = L * (FWD_SHARED + FWD_ROUTED)
REC_O = L * FWD_O
TIME_QUP = t_gemm(REC_QUP)
TIME_IDX = t_gemm(N_CSA * FWD_IDX_PROJ) + t_attn(N_CSA * FWD_IDX_SCORE)
TIME_CSA = t_attn(REC_CSA)
TIME_HCA = t_attn(REC_HCA)
TIME_MOE = t_gemm(REC_MOE)
TIME_O = t_gemm(REC_O)
TIME_FULL = FWD_TIME
TIME_SEL = TIME_QUP + TIME_IDX + TIME_O


def step_and_mfu(extra):
    step = FWD_TIME + BWD_TIME + COMM_EXPOSED + extra
    return step, MODEL_FLOPS / (PEAK * step)


STEP0, MFU0 = step_and_mfu(0)
STEP_FULL, MFU_FULL = step_and_mfu(TIME_FULL)
STEP_SEL, MFU_SEL = step_and_mfu(TIME_SEL)
H2D_SEL = OFFLOAD / BWD_TIME
D2H_LAYER = RT_IN / (FWD_TIME / L)
H2D_LAYER = RT_IN / (BWD_TIME / L)
NO_RECOMPUTE_KEEP = KEEP + L * (RMS + Q_UP + O_LAT) + L * (RT_GU + RT_ACT + RT_OUT) + L * (T * 2 * INTER * B + T * INTER * B)
H2D_NORE = NO_RECOMPUTE_KEEP / BWD_TIME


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
    return box


def rect(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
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
    cell.margin_left = Emu(40000)
    cell.margin_right = Emu(30000)
    cell.margin_top = Emu(8000)
    cell.margin_bottom = Emu(8000)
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
            color = WHITE if r == 0 else INK
            set_cell(tbl.cell(r, c), value, size, r == 0 or c == 0, color, fill)
    return shape


def card(slide, x, y, w, h, title, body, fill=TEAL_BG):
    rect(slide, x, y, w, h, fill)
    text(slide, x + 0.12, y + 0.08, w - 0.22, 0.28, title, 12, True, TEAL if fill == TEAL_BG else GOLD)
    text(slide, x + 0.12, y + 0.38, w - 0.22, h - 0.46, body, 11, False, INK)


def build():
    prs = Presentation()
    prs.slide_width = Inches(13.333)
    prs.slide_height = Inches(7.5)
    blank = prs.slide_layouts[6]
    foot = "8M=2^23    CP=EP=超节点1024    DP=1024个超节点    BF16激活    规划系数见末页"

    s = prs.slides.add_slide(blank)
    chrome(s, 1, "选择性重计算结论：便宜模块重算，大激活卸载到 DRAM", foot)
    card(s, 0.38, 0.74, 4.05, 1.55, "并行怎么切",
         f"总卡数 1,048,576 = DP 1024 × CP 1024。\n一个超节点 1024 卡同时做 CP 和 EP。\n每卡 {T} token，{EXP_CARD} 个路由专家。\n每层本卡专家 token {RT:,}。")
    card(s, 4.58, 0.74, 4.15, 1.55, "每卡要卸载多少",
         f"选择性检查点 {gb(KEEP):.0f} GB。\nHBM 可留给激活约 {gb(ACT_ROOM):.0f} GB。\n每卡卸载到 DRAM 约 {gb(OFFLOAD):.0f} GB。\n其中路由专家输入 {gb(L * RT_IN):.0f} GB。")
    card(s, 8.88, 0.74, 4.05, 1.55, "掩盖所需带宽",
         f"反向取回 {gb(OFFLOAD):.0f} GB，窗口 {BWD_TIME:.1f} s。\n掩盖 H2D 约 {H2D_SEL/1e9:.0f} GB/s。\n按层前向卸载路由输入，D2H 约 {D2H_LAYER/1e9:.0f} GB/s。\n不重计算则 H2D 约 {H2D_NORE/1e9:.0f} GB/s。",
         GOLD_BG)
    rows = [
        ["策略", "每卡激活", "重计算代价", "规划 MFU", "能否训练"],
        ["分数矩阵也保存", f"{gb(KEEP + N_CSA*(IDX_SCORE+CSA_SCORE)+N_HCA*HCA_SCORE):.0f} GB", "几乎不重算", "—", "不能，单层 HCA 分数就 207 GB"],
        ["中间激活全留、不重算", f"{gb(NO_RECOMPUTE_KEEP):.0f} GB", "0", f"{MFU0*100:.1f}% 仅当卸载被掩盖", "HBM 不够，必须卸载"],
        ["全层重计算", f"{gb(L*RES):.0f} GB 只留残差", f"+{TIME_FULL:.1f} s", f"{MFU_FULL*100:.1f}%", "能放下，但 MFU 最低"],
        ["DeepSeek 选择性重计算", f"{gb(KEEP):.0f} GB，其中 {gb(OFFLOAD):.0f} GB 进 DRAM", f"+{TIME_SEL:.1f} s", f"{MFU_SEL*100:.1f}%", "推荐"],
    ]
    table(s, 0.38, 2.48, 12.55, 2.55, rows, [2.3, 3.3, 2.2, 2.3, 2.45], 11)
    text(s, 0.38, 5.15, 12.55, 1.80,
         "重算 RMSNorm、Q 上投影、mHC 中间态、Indexer 分数、注意力分数，以及 MoE 的 gate/up/SwiGLU。\n"
         "HBM 留 61 层 mHC 残差共 49 GB，以及当前层工作集。DRAM 留注意力输出、压缩 KV、Indexer key 和路由专家输入；后者 909 GB，是卸载主体。\n"
         f"相对全层重计算，选择性重计算把规划 MFU 从 {MFU_FULL*100:.1f}% 提到 {MFU_SEL*100:.1f}%，增加 {(MFU_SEL-MFU_FULL)*100:.1f} 个百分点，相对提升 {(MFU_SEL/MFU_FULL-1)*100:.0f}%。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 2, "模型按 DeepSeek-V4 结构展开，题目没给的字段沿用 V4-Pro", foot)
    rows = [
        ["项目", "取值", "训练含义"],
        ["结构", "61 层：30 层 CSA + 31 层 HCA", "CSA 压缩比 4，再取 top-1024；HCA 压缩比 128，压缩后做稠密注意力"],
        ["宽度", "hidden 12288，192 头，head_dim 512", "Q 走 q_lora 2688；输出按 16 组、每组 rank 1792"],
        ["Indexer", "64 头 × 128 维，topk 1024", "只在 30 层 CSA 上，对压缩后的 key 打分"],
        ["局部窗口", "sliding_window 128", "每层另看最近 128 个未压缩 token"],
        ["MoE", "4096 路由专家 + 1 共享，每 token 选 74", "专家中间维 4352；前 3 层按 V4 用 hash 路由"],
        ["残差", "题目未给 hc_mult，按 V4 取 4", "mHC 把残差扩成 4 路，激活按 4 倍 hidden 计"],
        ["序列", "8M = 8,388,608", "CP 1024 后每卡 8192 token；全局每步 1024 条序列"],
        ["参数量", f"总计 {P_TOTAL/1e12:.2f} T，路由专家 {P_ROUTED/1e12:.2f} T", f"每 token 每层激活 MoE 参数 {(TOPK+1)*3*H*INTER/1e9:.2f} B"],
    ]
    table(s, 0.38, 0.68, 12.55, 4.85, rows, [1.5, 4.5, 6.55], 10)
    text(s, 0.38, 5.68, 12.55, 1.28,
         f"BF16 权重约 {gb(P_CARD_BF16):.0f} GB，再加 BF16 梯度就超过 388 GB。按 V4 精度，非专家 FP8、路由专家 FP4，权重约 {gb(P_CARD_MIX):.0f} GB；梯度与 Muon 动量做 DP ZeRO 后，训练状态约 {gb(STATE):.0f} GB。\n"
         f"再留 24 GB 工作区，HBM 可给激活约 {gb(ACT_ROOM):.0f} GB。61 层检查点大于这个数，选择性重计算之后仍要卸载。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 3, "每卡一层激活：分数矩阵不能留，路由专家输入是最大的可保留项", foot)
    rows = [
        ["激活", "CSA 一层", "HCA 一层", "61 层合计", "处理"],
        ["mHC 残差 4×hidden", f"{gb(RES):.2f} GB", f"{gb(RES):.2f} GB", f"{gb(L*RES):.1f} GB", "留 HBM"],
        ["RMSNorm 输出", f"{gb(RMS):.2f} GB", f"{gb(RMS):.2f} GB", f"{gb(L*RMS):.1f} GB", "重算"],
        ["Q 上投影", f"{gb(Q_UP):.2f} GB", f"{gb(Q_UP):.2f} GB", f"{gb(L*Q_UP):.1f} GB", "重算"],
        ["注意力输出", f"{gb(ATTN_OUT):.2f} GB", f"{gb(ATTN_OUT):.2f} GB", f"{gb(L*ATTN_OUT):.1f} GB", "卸载 DRAM"],
        ["压缩 KV，CP 汇聚后", f"{gb(CSA_KV):.2f} GB", f"{gb(HCA_KV):.2f} GB", f"{gb(N_CSA*CSA_KV+N_HCA*HCA_KV):.1f} GB", "卸载 DRAM"],
        ["Indexer key / topk", f"{gb(IDX_K):.2f} / {gb(TOPK_ID):.2f} GB", "无", f"{gb(N_CSA*(IDX_K+TOPK_ID)):.1f} GB", "key 卸载，topk 可留"],
        ["Indexer 分数，因果平均", f"{gb(IDX_SCORE):.1f} GB", "无", f"{gb(N_CSA*IDX_SCORE):.0f} GB", "不保存，反向重算"],
        ["注意力分数", f"{gb(CSA_SCORE):.2f} GB", f"{gb(HCA_SCORE):.1f} GB", f"{gb(N_CSA*CSA_SCORE+N_HCA*HCA_SCORE):.0f} GB", "不保存，Flash 重算"],
        ["路由专家输入", f"{gb(RT_IN):.2f} GB", f"{gb(RT_IN):.2f} GB", f"{gb(L*RT_IN):.0f} GB", "卸载 DRAM"],
        ["路由 gate/up/SwiGLU/输出", f"{gb(RT_GU+RT_ACT+RT_OUT):.1f} GB", f"{gb(RT_GU+RT_ACT+RT_OUT):.1f} GB", f"{gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB", "重算"],
    ]
    table(s, 0.28, 0.70, 12.75, 5.15, rows, [2.7, 1.7, 1.7, 2.0, 4.65], 10)
    text(s, 0.38, 6.00, 12.55, 0.95,
         f"CSA 压缩后全局长度 {S//4:,}，HCA 压缩后 {S//128:,}。CP 第二阶段 all-gather 之后，每张卡都持有完整压缩 KV，所以 CSA 一层压缩 KV 是 {gb(CSA_KV):.2f} GB，不是按 8192 token 再除一次。\n"
         f"路由专家输入按负载均衡估算：一条 8M 序列 × 74 个专家 / 1024 卡 = {RT:,} token/卡/层，BF16 下 {gb(RT_IN):.2f} GB。",
         12)

    s = prs.slides.add_slide(blank)
    chrome(s, 4, "按 DeepSeek 训练口径：重算归一化和上投影，保留计算密集算子的结果", foot)
    rows = [
        ["模块", "DeepSeek 做法", "本模型每卡 61 层", "原因"],
        ["RMSNorm、mHC 中间态", "V3 重算 RMSNorm；V4 重算层间隐状态和归一化输入", f"约 {gb(L*(RMS+RES)):.0f} GB", "逐元素或小矩阵，重算便宜"],
        ["Q 上投影", "V3 重算 MLA up-projection", f"{gb(L*Q_UP):.0f} GB", "由 2688 维 latent 扩到 192×512，反向可重做"],
        ["Indexer 与注意力分数", "融合核，不落完整分数矩阵", f"Indexer {gb(N_CSA*IDX_SCORE):.0f} GB，HCA 分数 {gb(N_HCA*HCA_SCORE):.0f} GB", "8M 下分数矩阵无法保存"],
        ["输出分组投影", "可由注意力输出重算", f"{gb(L*O_LAT):.0f} GB", "输入已是注意力输出，重算只是两次 GEMM"],
        ["MoE SwiGLU", "保存专家输入，反向重算 gate/up/激活", f"中间量约 {gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB", "专家 token 多，中间激活比输入更大"],
        ["压缩 KV、注意力输出、专家输入", "计算密集，V4 避免重算这类算子", f"合计约 {gb(KEEP-L*RES):.0f} GB", "重算它们等于再做一遍注意力和 MoE"],
    ]
    table(s, 0.28, 0.70, 12.75, 4.35, rows, [2.5, 4.3, 3.3, 2.65], 10)
    text(s, 0.38, 5.20, 12.55, 1.7,
         "V4 的原则是：重算层间隐状态和全部归一化输入，注意力和专家 GEMM 保留结果。本配置把这条原则落到 8M 序列上。\n"
         f"选择性保留下来的检查点是 {gb(KEEP):.0f} GB/卡。HBM 激活额度约 {gb(ACT_ROOM):.0f} GB，所以不是“算完重算就都能留在 HBM”。\n"
         "HBM 放置顺序：先放 61 层残差 49 GB，再放当前层工作集。其余检查点按层写入 DRAM，反向用到该层时再取回。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 5, "卸载量与掩盖带宽：按层流水，而不是等整步结束再搬", foot)
    rows = [
        ["口径", "每卡数据量", "掩盖窗口", "所需带宽"],
        ["选择性检查点总量", f"{gb(KEEP):.0f} GB", "—", "—"],
        ["HBM 留下的激活", f"{gb(ACT_ROOM):.0f} GB", "训练全程", "不走 H2D"],
        ["每卡卸载到 DRAM", f"{gb(OFFLOAD):.0f} GB", "—", "DRAM 容量至少按此预留"],
        ["反向整段取回", f"{gb(OFFLOAD):.0f} GB", f"反向 {BWD_TIME:.2f} s", f"H2D {H2D_SEL/1e9:.0f} GB/s"],
        ["前向按层卸载路由输入", f"{gb(RT_IN):.2f} GB/层", f"下一层前向 {FWD_TIME/L*1e3:.0f} ms", f"D2H {D2H_LAYER/1e9:.0f} GB/s"],
        ["反向按层取回路由输入", f"{gb(RT_IN):.2f} GB/层", f"本层反向 {BWD_TIME/L*1e3:.0f} ms", f"H2D {H2D_LAYER/1e9:.0f} GB/s"],
        ["不重计算，中间激活全留", f"{gb(NO_RECOMPUTE_KEEP):.0f} GB", f"反向 {BWD_TIME:.2f} s", f"H2D {H2D_NORE/1e9:.0f} GB/s"],
        ["若再保存分数矩阵", f"另加 {gb(N_CSA*(IDX_SCORE+CSA_SCORE)+N_HCA*HCA_SCORE):.0f} GB", "单层就超过 HBM", "不能靠加大 H2D 解决"],
    ]
    table(s, 0.28, 0.70, 12.75, 4.55, rows, [3.3, 2.5, 3.3, 3.65], 11)
    text(s, 0.38, 5.42, 12.55, 1.5,
         "题目给了超节点内 448×8 GB/s、超节点间 448 GB/s，没有给 H2D 峰值。上表是把搬运藏进计算窗口所需的有效带宽，不是某条链路的标称值。\n"
         f"路由输入是卸载主体。前向一层 {FWD_TIME/L*1e3:.0f} ms，要在下一层算完前把 {gb(RT_IN):.1f} GB 写到 DRAM，D2H 要约 {D2H_LAYER/1e9:.0f} GB/s。反向一层窗口更长，H2D 要约 {H2D_LAYER/1e9:.0f} GB/s。\n"
         "若 H2D 低于这个数，取回会露在反向临界路径上，step 变长，MFU 按同样比例下降。双缓冲可以让搬运和计算重叠，但不能减少总字节数。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 6, "各模块从重算改为保留：省下的时间，以及换来的显存和 H2D", foot)
    rows = [["模块", "重算耗时", "若保留，61 层激活", "相对全重计算 MFU", "相对提升", "额外 H2D"]]
    modules = [
        ("Q 上投影", TIME_QUP, L * Q_UP),
        ("Indexer", TIME_IDX, N_CSA * IDX_SCORE),
        ("CSA 核心注意力", TIME_CSA, N_CSA * CSA_SCORE),
        ("HCA 核心注意力", TIME_HCA, N_HCA * HCA_SCORE),
        ("MoE 专家 FFN", TIME_MOE, L * (RT_GU + RT_ACT + RT_OUT)),
        ("输出投影", TIME_O, L * O_LAT),
    ]
    for name, tm, mem in modules:
        _, mfu = step_and_mfu(TIME_FULL - tm)
        rows.append([
            name,
            f"{tm*1e3:.0f} ms",
            f"{gb(mem):.0f} GB",
            f"{mfu*100:.2f}%  ({(mfu-MFU_FULL)*100:+.2f} 个百分点)",
            f"{(mfu/MFU_FULL-1)*100:.1f}%",
            f"{(mem/BWD_TIME)/1e9:.1f} GB/s",
        ])
    rows.append(["六项都保留，即不重计算", "0", f"{gb(NO_RECOMPUTE_KEEP):.0f} GB", f"{MFU0*100:.1f}%", f"{(MFU0/MFU_FULL-1)*100:.0f}%", f"{H2D_NORE/1e9:.0f} GB/s"])
    rows.append(["推荐选择性组合", f"{TIME_SEL*1e3:.0f} ms", f"{gb(KEEP):.0f} GB", f"{MFU_SEL*100:.1f}%", f"{(MFU_SEL/MFU_FULL-1)*100:.0f}%", f"{H2D_SEL/1e9:.0f} GB/s"])
    table(s, 0.22, 0.70, 12.9, 4.35, rows, [2.3, 1.5, 2.3, 3.3, 1.5, 2.0], 10)
    text(s, 0.38, 5.20, 12.55, 1.7,
         f"全层重计算的规划 MFU 是 {MFU_FULL*100:.1f}%。单独把 MoE 专家 FFN 改为保留，MFU 升到约 {step_and_mfu(TIME_FULL-TIME_MOE)[1]*100:.1f}%，但这会多留约 {gb(L*(RT_GU+RT_ACT+RT_OUT)):.0f} GB，H2D 再增加约 {(L*(RT_GU+RT_ACT+RT_OUT)/BWD_TIME)/1e9:.0f} GB/s，不划算。\n"
         f"HCA 核心注意力和 Indexer 是另外两项重算大头，但 HCA 分数一层 {gb(HCA_SCORE):.0f} GB、Indexer 分数一层 {gb(IDX_SCORE):.0f} GB，保留它们会先把显存和 H2D 打满。\n"
         "Q 上投影和输出投影重算都不到 0.2 s，保留它们对 MFU 的提升不到 0.2 个百分点，继续重算。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 7, "一步时间与 MFU：选择性重计算主要赢在少做一遍注意力和 MoE", foot)
    rows = [
        ["项目", "每卡数量", "说明"],
        ["前向模型 FLOPs", f"{FWD/1e15:.2f} PFLOP", f"CSA 一层 {FWD_CSA/1e12:.0f} TFLOP，HCA 一层 {FWD_HCA/1e12:.0f} TFLOP"],
        ["前向时间", f"{FWD_TIME:.2f} s", "GEMM 按峰值 55%，Indexer/注意力按峰值 40%"],
        ["反向时间", f"{BWD_TIME:.2f} s", "按前向的 2 倍计"],
        ["暴露通信", f"{COMM_EXPOSED:.2f} s", "EP/CP 走超节点内 3584 GB/s，按 50% 重叠；DP 梯度走超节点间 448 GB/s"],
        ["不重计算 step", f"{STEP0:.2f} s", f"MFU {MFU0*100:.1f}%，前提是激活放得下或卸载完全掩盖"],
        ["全层重计算 step", f"{STEP_FULL:.2f} s", f"MFU {MFU_FULL*100:.1f}%，多付一次前向"],
        ["选择性重计算 step", f"{STEP_SEL:.2f} s", f"MFU {MFU_SEL*100:.1f}%，只重算 Q 上投影、Indexer、输出投影"],
        ["MFU 公式", "模型 FLOPs / (6 PFLOPS × step)", f"分子固定为 {MODEL_FLOPS/1e15:.1f} PFLOP，重计算只增加分母"],
    ]
    table(s, 0.28, 0.70, 12.75, 4.35, rows, [2.4, 2.6, 7.75], 11)
    text(s, 0.38, 5.22, 12.55, 1.7,
         f"HCA 一层核心注意力 {FWD_HCA_CORE/1e12:.0f} TFLOP，CSA 一层 Indexer 打分 {FWD_IDX_SCORE/1e12:.0f} TFLOP，路由专家 GEMM {FWD_ROUTED/1e12:.0f} TFLOP。这三项决定了“哪些不能重算”。\n"
         f"Q 上投影 61 层重算只要 {TIME_QUP*1e3:.0f} ms，输出投影 {TIME_O*1e3:.0f} ms，Indexer 重算约 {TIME_IDX:.2f} s。选择性重计算合计约 {TIME_SEL:.2f} s，远小于全层重计算的 {TIME_FULL:.2f} s。\n"
         "通信方面，CP 与 EP 都放在超节点内。DP=1024 的梯度同步跨超节点，规划里约 1.4 s，已经计入上面的暴露通信。",
         13)

    s = prs.slides.add_slide(blank)
    chrome(s, 8, "口径、假设，以及这组数字不能直接当成实测 MFU 的原因", foot)
    rows = [
        ["假设", "本文取值", "若改变会怎样"],
        ["8M 的定义", "8 × 1024 × 1024 = 8,388,608", "若按 8,000,000，CP 不能整除，每卡 token 不再是 8192"],
        ["micro-batch", "每个 DP 副本 1 条 8M 序列", "序列条数增加时，激活、FLOPs、EP 通信量近似线性增加"],
        ["TP / PP", "题目未给，按 TP=1、PP=1", "若加 PP，常驻激活按流水段数下降，卸载量同步下降"],
        ["层类型", "沿用 V4-Pro：前两层 HCA，其后 CSA/HCA 交替", "题目 JSON 没有 compress_ratios"],
        ["mHC", "hc_mult=4", "题目 JSON 没有该字段；若不用 mHC，残差激活降为 1/4"],
        ["负载", "专家负载均衡", "热点专家会抬高单卡路由 token 和专家输入"],
        ["算力效率", "GEMM 55%，注意力 40%，互联 70%", "效率升高则 step 变短，掩盖同样字节所需带宽升高"],
        ["H2D / DRAM", "题目未给峰值和容量", "只给出所需带宽和每卡卸载容量，不判断链路是否够"],
        ["超节点带宽", "节点内按 448×8=3584 GB/s 每卡", "若 448×8 是别的口径，EP/CP 时间要重算，MFU 里的通信项会变"],
    ]
    table(s, 0.22, 0.70, 12.9, 5.15, rows, [2.1, 5.3, 5.5], 10)
    text(s, 0.38, 6.00, 12.55, 0.95,
         "参考的是 DeepSeek-V3 的 RMSNorm 与上投影重计算，以及 DeepSeek-V4 的 mHC 选择性重计算、压缩注意力和两阶段 CP。参数量、激活和 MFU 都按本题给出的宽度、卡数和 8M 序列重算，不是 V4-Pro 原模型的训练日志。\n"
         "规划 MFU 用来比较重计算策略，不代表这套集群已经达到的实测利用率。",
         12)

    prs.save(OUT)
    print(f"saved {OUT}")
    print(f"KEEP {gb(KEEP):.1f} OFFLOAD {gb(OFFLOAD):.1f} H2D {H2D_SEL/1e9:.1f} MFU {MFU_SEL*100:.2f}")


if __name__ == "__main__":
    build()

#!/usr/bin/env python3
"""Huawei-template deck: Ascend 950 MoE path Mega Gate + MegaMoE."""

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.oxml.xmlchemy import OxmlElement
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "mega-gate-megamoe-950.pptx"
FONT = "Noto Sans CJK SC"

INK, RED, NAVY = "181C23", "C7000B", "1F4E79"
WHITE, MUTED, LINE = "FFFFFF", "5C6570", "D9DDE3"
TEAL, GOLD = "0E7A76", "8A5A12"
TEAL_BG, RED_BG, BLUE_BG, GOLD_BG = "E7F4F3", "FDECEC", "E8EEF5", "F8F1E3"
GRAY_BG = "F4F6F8"
SLIDE_W, SLIDE_H = 13.333, 7.5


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


def text(slide, x, y, w, h, value, size=12, bold=False, color=INK, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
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


def rect(slide, x, y, w, h, fill, line=None, lw=0.75):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    return shape


def rrect(slide, x, y, w, h, fill, line=None, lw=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line is None:
        shape.line.fill.background()
    else:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(lw)
    shape.adjustments[0] = 0.08
    return shape


def chrome(slide, page, total, title, subtitle=None):
    rect(slide, 0, 0, SLIDE_W, 0.08, RED)
    rect(slide, 0, 0.08, SLIDE_W, 0.72, WHITE)
    rect(slide, 0.38, 0.28, 0.08, 0.32, RED)
    text(slide, 0.58, 0.18, 10.6, 0.36, title, size=22, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
    if subtitle:
        text(slide, 0.58, 0.52, 11.2, 0.24, subtitle, size=11, color=MUTED, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 0.38, 7.18, 12.55, 0.01, LINE)
    text(slide, 0.38, 7.22, 9.4, 0.22, "DeepGEMM-Ascend  fd5d22d  ·  2026-11-26  ·  Ascend 950DT", size=10, color=MUTED)
    text(slide, 10.6, 7.22, 2.3, 0.22, f"{page} / {total}", size=10, color=MUTED, align=PP_ALIGN.RIGHT)


def chip(slide, x, y, w, h, label, fill, fg=WHITE, size=11):
    rrect(slide, x, y, w, h, fill)
    text(slide, x + 0.04, y, w - 0.08, h, label, size=size, bold=True, color=fg, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)


def arrow_right(slide, x, y, w, h, fill=LINE):
    shape = slide.shapes.add_shape(MSO_SHAPE.RIGHT_ARROW, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def build():
    prs = Presentation()
    prs.slide_width = Inches(SLIDE_W)
    prs.slide_height = Inches(SLIDE_H)
    blank = prs.slide_layouts[6]
    total = 10

    # 1 cover
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    rect(s, 0, 0, 0.18, SLIDE_H, RED)
    text(s, 0.62, 1.55, 11.5, 0.32, "昇腾 950  ·  MoE 主实现", size=16, bold=True, color=RED)
    text(s, 0.62, 2.05, 12.0, 1.3, "Mega Gate + MegaMoE\n源码路径与通算掩盖", size=36, bold=True, color=INK)
    text(s, 0.62, 3.7, 11.2, 0.7, "DeepGEMM-Ascend 公开提交 2026-11-26\n对照仓库测试基线：独立 Gate GEMM，以及 DeepEP Dispatch / Combine 加分组 GEMM", size=15, color=MUTED)
    for i, (k, v) in enumerate((
        ("对象", "bf16_mega_gate\nfp8_fp4_mega_moe"),
        ("芯片模型", "32 AIC + 64 AIV\nL1 512 KB · UB 256 KB"),
        ("融合边界", "Gate 与 MegaMoE\n仍是两次 kernel"),
    )):
        x = 0.62 + i * 4.05
        rrect(s, x, 4.85, 3.8, 1.35, GRAY_BG, LINE)
        text(s, x + 0.18, 4.98, 3.45, 0.28, k, size=12, bold=True, color=RED)
        text(s, x + 0.18, 5.32, 3.45, 0.72, v, size=14, color=INK)
    text(s, 0.62, 6.9, 11.5, 0.28, "依据 csrc/apis、jit_kernels、include/deep_gemm 与 tests/test_mega_*.py", size=11, color=MUTED)

    # 2 answers
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 2, total, "三问结论", "先给判断，后面三页用流程图和时序展开")
    cards = [
        ("1  业务流程", "AS IS 是多 kernel 串行。TO BE 收成两次融合 kernel：Mega Gate 一次做完路由 GEMM 与 TopK；MegaMoE 一次做完分发、共享专家、路由专家和回传。两核之间仍要量化激活并写入对称缓冲。"),
        ("2  资源与掩盖", "两核都按 mix(1,2) 启动。MegaMoE 固定占满 32 AIC + 64 AIV。Gate 内部 AIC 做 GEMM、AIV 做打分，多 wave 时流水。MegaMoE 把共享专家、远端拉取、专家计算、回传和提前归约叠在同一核内。"),
        ("3  继续优化", "优先收掉 Gate 与 MegaMoE 之间的主机边界；再处理 AIV0 的 FP4 展开、BF16 回传、小 batch 元数据等待，以及共享专家排在路由计算之前的调度顺序。"),
    ]
    for i, (title, body) in enumerate(cards):
        y = 1.15 + i * 1.9
        rrect(s, 0.42, y, 12.5, 1.75, WHITE, LINE, 1.0)
        rect(s, 0.42, y, 0.1, 1.75, RED)
        text(s, 0.75, y + 0.16, 11.8, 0.36, title, size=18, bold=True, color=INK)
        text(s, 0.75, y + 0.62, 11.8, 0.95, body, size=14, color=INK)

    # 3 AS IS
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 3, total, "AS IS：多算子串行", "测试基线把通信和计算拆开，阶段之间要等齐")
    text(s, 0.42, 1.05, 6.0, 0.3, "路由", size=13, bold=True, color=NAVY)
    gate_steps = [("BF16 隐状态", BLUE_BG, INK), ("Gate GEMM", BLUE_BG, INK), ("打分 / TopK", GOLD_BG, INK), ("物理专家映射", GOLD_BG, INK)]
    for i, (lab, fill, fg) in enumerate(gate_steps):
        x = 0.42 + i * 3.2
        chip(s, x, 1.42, 2.85, 0.52, lab, fill, fg, 13)
        if i < 3:
            text(s, x + 2.82, 1.48, 0.4, 0.4, "→", size=16, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
    text(s, 0.42, 2.15, 12.2, 0.28, "参考实现：aclnn BF16 GEMM 写出 logits，再单独做 sqrtsoftplus、TopK 和副本映射。", size=12, color=MUTED)

    text(s, 0.42, 2.6, 8.0, 0.3, "专家计算与通信", size=13, bold=True, color=NAVY)
    moe = [
        ("FP8 激活", BLUE_BG),
        ("DeepEP\nDispatch", RED_BG),
        ("Grouped\nLinear1", BLUE_BG),
        ("SwiGLU\n再量化", GOLD_BG),
        ("Grouped\nLinear2", BLUE_BG),
        ("DeepEP\nCombine", RED_BG),
    ]
    for i, (lab, fill) in enumerate(moe):
        x = 0.42 + i * 2.12
        rrect(s, x, 3.02, 1.95, 0.95, fill, LINE)
        text(s, x + 0.06, 3.08, 1.83, 0.82, lab, size=13, bold=True, color=INK, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        if i < 5:
            text(s, x + 1.88, 3.28, 0.28, 0.4, "→", size=14, bold=True, color=MUTED, align=PP_ALIGN.CENTER)
    rrect(s, 0.42, 4.2, 6.05, 1.15, TEAL_BG, TEAL)
    text(s, 0.58, 4.32, 5.75, 0.9, "共享专家另走两条 GEMM\nLinear1 → SwiGLU → Linear2，结果在 Combine 里相加", size=13, color=INK)
    rrect(s, 6.7, 4.2, 6.2, 1.15, RED_BG, RED)
    text(s, 6.86, 4.32, 5.9, 0.9, "基线注释写明 without communication overlap\nDispatch 完成前不能开始路由专家 GEMM", size=13, color=INK)
    text(s, 0.42, 5.55, 12.4, 1.4, "这一路径的代价是启动次数和中间落盘：logits、展开后的接收缓冲、Linear1 的 BF16 结果、再量化后的 Linear2 输入、Combine 前的专家输出，都要单独写回 HBM。\n通信 kernel 与计算 kernel 分开发射，AIV 在通信阶段被 Dispatch / Combine 占用，计算阶段再被 SwiGLU 和量化占用。", size=13, color=INK)

    # 4 TO BE
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 4, total, "TO BE：两个融合算子", "Gate 与 MegaMoE 各自一次 launch，中间仍有一次主机衔接")
    flow = [("BF16 隐状态", BLUE_BG, INK), ("Mega Gate", NAVY, WHITE), ("量化并写入对称缓冲", GOLD_BG, INK), ("MegaMoE", TEAL, WHITE), ("BF16 / FP32 输出", BLUE_BG, INK)]
    for i, (lab, fill, fg) in enumerate(flow):
        x = 0.4 + i * 2.58
        chip(s, x, 1.08, 2.28, 0.46, lab, fill, fg, 12)
        if i < 4:
            text(s, x + 2.24, 1.12, 0.36, 0.38, "→", size=14, bold=True, color=MUTED, align=PP_ALIGN.CENTER)

    rrect(s, 0.4, 1.72, 6.15, 5.22, WHITE, NAVY, 1.25)
    rect(s, 0.4, 1.72, 6.15, 0.42, NAVY)
    text(s, 0.55, 1.76, 5.85, 0.34, "Mega Gate    bf16_mega_gate", size=15, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    gate_flow = [
        ("AIC", "BF16 GEMM，K 可切分；FP32 partial 写入 scratch"),
        ("AIV", "K 段求和、sqrtsoftplus、bias、TopK、共享专家拼接"),
        ("AIV", "逻辑专家映射到物理副本，写出 topk_idx / weights"),
        ("约束", "H 为 128 倍数，专家数 ≤ 512，TopK ≤ 32，打分仅 sqrtsoftplus"),
    ]
    for i, (who, what) in enumerate(gate_flow):
        y = 2.32 + i * 1.08
        chip(s, 0.62, y, 0.85, 0.42, who, RED if who != "约束" else GOLD, WHITE, 12)
        text(s, 1.6, y - 0.08, 4.7, 0.78, what, size=13, color=INK, anchor=MSO_ANCHOR.MIDDLE)

    rrect(s, 6.78, 1.72, 6.15, 5.22, WHITE, TEAL, 1.25)
    rect(s, 6.78, 1.72, 6.15, 0.42, TEAL)
    text(s, 6.93, 1.76, 5.85, 0.34, "MegaMoE    fp8_fp4_mega_moe", size=15, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
    moe_flow = [
        ("AIV0", "512 线程写路由元数据，并向对端对称缓冲发布计数"),
        ("AIV1", "按专家从对端拉取 FP8 token 与 scale，写入环形缓冲"),
        ("AIC", "大批量先做完共享专家，再交错路由 Linear1 / Linear2"),
        ("AIV", "SwiGLU、再量化、BF16 回推、加权归约，可选 RMSNorm"),
    ]
    for i, (who, what) in enumerate(moe_flow):
        y = 2.32 + i * 1.08
        chip(s, 7.0, y, 0.85, 0.42, who, TEAL, WHITE, 12)
        text(s, 7.98, y - 0.08, 4.7, 0.78, what, size=13, color=INK, anchor=MSO_ANCHOR.MIDDLE)

    # 5 timing
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 5, total, "打开后的时序与掩盖", "色块是同一时间轴上的占用；空白表示该单元在等前序结果")
    text(s, 0.4, 1.02, 2.2, 0.28, "AS IS", size=13, bold=True, color=RED)
    asis = [
        (0.4, 1.55, "Gate GEMM", NAVY),
        (2.15, 1.2, "TopK", GOLD),
        (3.5, 1.35, "Quant", "5C6570"),
        (5.0, 1.7, "Dispatch", RED),
        (6.85, 1.45, "L1", NAVY),
        (8.45, 1.15, "SwiGLU", GOLD),
        (9.75, 1.35, "L2", NAVY),
        (11.25, 1.6, "Combine", RED),
    ]
    rect(s, 0.4, 1.42, 12.5, 0.72, GRAY_BG)
    for x, w, lab, fill in asis:
        chip(s, x, 1.52, w, 0.52, lab, fill, WHITE, 11)
    text(s, 0.4, 2.22, 12.4, 0.28, "共享专家 GEMM 排在路由路径之外，基线在 Combine 前单独算完再相加。", size=12, color=MUTED)

    text(s, 0.4, 2.62, 3.2, 0.28, "TO BE  Mega Gate", size=13, bold=True, color=NAVY)
    lanes = [("AIC", 3.0), ("AIV", 3.62)]
    for name, y in lanes:
        text(s, 0.4, y, 0.7, 0.42, name, size=12, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        rect(s, 1.15, y, 11.7, 0.5, GRAY_BG)
    chip(s, 1.25, 3.04, 3.3, 0.42, "Wave0 GEMM", NAVY, WHITE, 11)
    chip(s, 4.7, 3.04, 3.3, 0.42, "Wave1 GEMM", NAVY, WHITE, 11)
    chip(s, 8.15, 3.04, 2.4, 0.42, "尾 wave", NAVY, WHITE, 11)
    chip(s, 3.3, 3.66, 3.4, 0.42, "Wave0 打分 TopK", GOLD, WHITE, 11)
    chip(s, 6.85, 3.66, 3.4, 0.42, "Wave1 打分 TopK", GOLD, WHITE, 11)
    text(s, 1.15, 4.18, 11.6, 0.28, "任务数超过核数时进入 pipeline：AIV 消费已发布的完整 token 行，同时 AIC 做下一 wave。", size=12, color=MUTED)

    text(s, 0.4, 4.52, 4.0, 0.28, "TO BE  MegaMoE", size=13, bold=True, color=TEAL)
    moe_lanes = [("AIC", 4.88), ("AIV0", 5.42), ("AIV1", 5.96)]
    for name, y in moe_lanes:
        text(s, 0.4, y, 0.75, 0.42, name, size=12, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        rect(s, 1.2, y, 11.65, 0.46, GRAY_BG)
    chip(s, 1.3, 4.92, 2.3, 0.38, "共享 L1/L2", TEAL, WHITE, 11)
    chip(s, 3.75, 4.92, 2.5, 0.38, "路由 L1", NAVY, WHITE, 11)
    chip(s, 6.4, 4.92, 2.5, 0.38, "路由 L2", NAVY, WHITE, 11)
    chip(s, 9.05, 4.92, 2.2, 0.38, "收尾 GEMM", NAVY, WHITE, 11)
    chip(s, 1.3, 5.46, 2.5, 0.38, "元数据", RED, WHITE, 11)
    chip(s, 3.95, 5.46, 3.3, 0.38, "FP4 权重展开", GOLD, WHITE, 11)
    chip(s, 7.4, 5.46, 3.5, 0.38, "提前归约", TEAL, WHITE, 11)
    chip(s, 2.5, 6.0, 2.6, 0.38, "拉取 token", RED, WHITE, 11)
    chip(s, 5.25, 6.0, 2.8, 0.38, "SwiGLU / 量化", GOLD, WHITE, 11)
    chip(s, 8.2, 6.0, 4.4, 0.38, "回推 + 归约，收到最后一块后结束", TEAL, WHITE, 11)
    text(s, 1.2, 6.5, 11.6, 0.5, "示意大批量默认顺序，不是实测周期。共享专家不依赖路由元数据。AIV 在权重展开和 epilogue 间隙做提前归约；low_latency 把 UB 留给回推，归约放到计算之后。", size=12, color=INK)

    # 6 resources
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 6, total, "资源占用", "源码把 950DT 建成 32 个 AI Core，每核 1 个 AIC 加 2 个 AIV")
    headers = ["项目", "Mega Gate", "MegaMoE"]
    rows = [
        ("启动", "num_sms 个 block，mix(1,2)", "固定 32 block，且 num_sms 必须等于 32"),
        ("AIC", "BF16×BF16 GEMM，FP32 累加", "FP8×FP8 GEMM；路由权重由 AIV0 先展开"),
        ("AIV0 / AIV1", "两路 AIV 都做打分、TopK、写回", "AIV0 元数据+权重展开；AIV1 拉取、epilogue、回推"),
        ("片上", "L1 放 A/B；UB 放分数、排名和可选映射", "L1 512 KB 分 A、B、scale；每 AIV UB 256 KB"),
        ("片外暂存", "tokens × K切分 × 对齐专家数 × 4 B", "对称缓冲按容量预留，整体 2 MB 对齐"),
        ("通信资源", "单卡，无跨卡访问", "HCCL 对称内存；AIV 用 MTE2/MTE3 做 UBMEM 拉取和推送"),
        ("核间同步", "wave 末 AIC 等两路 AIV 写完 partial", "进度计数分 4 片；块就绪后才进入下一阶段"),
    ]
    col_w = [1.7, 5.15, 5.55]
    x0, y0, rh = 0.42, 1.12, 0.72
    rect(s, x0, y0, sum(col_w), 0.42, NAVY)
    xx = x0
    for w, htxt in zip(col_w, headers):
        text(s, xx + 0.08, y0, w - 0.12, 0.42, htxt, size=12, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        xx += w
    for r, row in enumerate(rows):
        y = y0 + 0.42 + r * rh
        bg = WHITE if r % 2 == 0 else GRAY_BG
        rect(s, x0, y, sum(col_w), rh, bg, LINE, 0.6)
        xx = x0
        for c, (w, val) in enumerate(zip(col_w, row)):
            text(s, xx + 0.08, y, w - 0.12, rh, val, size=11, bold=(c == 0), color=INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w
    text(s, 0.42, 6.7, 12.4, 0.38, "MegaMoE 的 L1 布局：A 3×64 KB，B 3×64 KB，scale 各 4×16 KB。共享专家与路由专家复用同一块 L1B。", size=12, color=MUTED)

    # 7 communication
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 7, total, "通信掩盖", "Mega Gate 无跨卡通信；MegaMoE 的跨卡流量由 AIV 直接读写对称内存")
    boxes = [
        (0.4, "1  元数据", "AIV0 的 SIMT 线程统计本卡发往各专家的 token，把计数和路由记录写到目标卡。大批量模式等计数到齐后再建前缀；low_latency 用到达位提前发布。"),
        (4.7, "2  Dispatch 拉取", "AIV1 从源卡对称缓冲读取 FP8 token 和 scale，写入本地环形缓冲。环形深度按 32 核和 N 向分块计算，计算窗口之外再留两批完成块。"),
        (9.0, "3  Combine 回推", "Linear2 结果按源 token 的 TopK 槽位推回源卡。源卡 AIV 等该路由的生产块就绪后，把各路 BF16 结果加权相加。"),
    ]
    for x, title, body in boxes:
        rrect(s, x, 1.12, 3.95, 2.55, WHITE, LINE)
        rect(s, x, 1.12, 3.95, 0.42, RED)
        text(s, x + 0.12, 1.16, 3.7, 0.34, title, size=14, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.14, 1.66, 3.66, 1.85, body, size=12, color=INK)

    text(s, 0.42, 3.85, 12.4, 0.3, "掩盖关系", size=14, bold=True, color=INK)
    covers = [
        ("共享专家先行", "共享 Linear1 不依赖路由计数，元数据构建期间 AIC 已经在算共享专家。"),
        ("拉取与计算交错", "AIV1 每步拉 2 行；一块 token 的 Linear1 输入齐了就发布 Dispatched，AIC 不必等全部专家收齐。"),
        ("Linear1 前瞻", "调度器在 Linear2 之前保留一段 Linear1 前瞻，让下一波激活先准备好。"),
        ("提前归约", "非 low_latency 时，AIV0 在权重展开的 K 循环里、AIV1 在 epilogue 间隙里，对已就绪 token 做归约。"),
        ("low_latency 取舍", "T≤4096 且每 token 专家不重复。减少提前归约，换更快的小 batch 分发和尾部预取。"),
        ("公开带宽口径", "README 的 Comm 只计远端 FP8 拉取加 BF16 回推。EP8 下约 33–135 GB/s，通信被计算窗口盖住。"),
    ]
    for i, (t, b) in enumerate(covers):
        x = 0.42 + (i % 3) * 4.25
        y = 4.25 + (i // 3) * 1.35
        rrect(s, x, y, 4.08, 1.22, GRAY_BG)
        text(s, x + 0.12, y + 0.08, 3.84, 0.3, t, size=13, bold=True, color=NAVY)
        text(s, x + 0.12, y + 0.42, 3.84, 0.72, b, size=11, color=INK)

    # 8 next
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 8, total, "后续优化方向", "都来自当前源码边界，不引入仓库里尚未实现的路径")
    items = [
        ("01", "收掉两核之间的主机段", "Gate 输出 topk 后，调用方仍要量化 BF16 激活、写入对称缓冲再启动 MegaMoE。这段拷贝和量化目前不在任一融合核内。"),
        ("02", "让 Gate 与共享专家衔接", "共享专家不依赖路由结果。Gate 结束后可先启动共享专家，但当前 API 要等 MegaMoE 整核启动，共享计算不能提前。"),
        ("03", "减轻 AIV0 权重展开", "路由权重以 FP4 存放，AIV0 展开成 FP8 再送入 L1B。大批量时 NZ 缓冲只留 1 级，展开和 AIC 消费容易互相等待。"),
        ("04", "降低回传字节", "测试口径里远端每 token 按 hidden×3 字节计：FP8 拉取加 BF16 回推。回推仍是 BF16，Combine 带宽被输出位宽限制。"),
        ("05", "缩短元数据等待", "跨卡计数、前缀和块进度都靠 AIV 轮询。EP 增大或专家倾斜时，这段等待会露在计算窗口外面。"),
        ("06", "重排共享专家位置", "默认先做共享 Linear1。low_latency 已把首波路由拉取提前；大批量仍可能让共享专家占住开头的 AIC 时间。"),
        ("07", "补齐公开对照数", "README 给出 MegaMoE 时延和 Comm GB/s，没有 Mega Gate 时延表，也没有相对 DeepEP 基线的加速比。后续应用同口径补上。"),
        ("08", "确定性与切分的代价", "打开确定性算法后，Gate 把 K 切分上限压到 4，并固定归约行宽。批次不变，但小 batch 的并行度下降。"),
    ]
    for i, (num, title, body) in enumerate(items):
        x = 0.38 + (i % 2) * 6.48
        y = 1.08 + (i // 2) * 1.48
        rrect(s, x, y, 6.28, 1.36, WHITE, LINE)
        text(s, x + 0.14, y + 0.1, 0.6, 0.32, num, size=14, bold=True, color=RED)
        text(s, x + 0.78, y + 0.1, 5.3, 0.32, title, size=14, bold=True, color=INK)
        text(s, x + 0.16, y + 0.5, 5.96, 0.76, body, size=12, color=INK)

    # 9 timing compare
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 9, total, "端到端完成时刻前移：当前 AIV 对比假设 CCU", "同一时间轴。后一步等前一步。比例按源码依赖排列，用来标出完成时刻")

    text(s, 0.38, 0.96, 2.4, 0.22, "必须等待的依赖", size=12, bold=True, color=NAVY, anchor=MSO_ANCHOR.MIDDLE)
    deps = [
        (0.38, "1 元数据", RED),
        (2.22, "2 拉取 token", RED),
        (4.06, "3 Linear1", NAVY),
        (5.90, "4 SwiGLU", GOLD),
        (7.74, "5 Linear2", NAVY),
        (9.58, "6 回推", RED),
        (11.42, "7 归约", TEAL),
    ]
    for i, (x, label, fill) in enumerate(deps):
        chip(s, x, 1.20, 1.62, 0.30, label, fill, WHITE, 11)
        if i < len(deps) - 1:
            arrow_right(s, x + 1.64, 1.28, 0.16, 0.14, "8A93A0")

    # Shared axis: both bars end exactly on their finish lines.
    axis_x, now_end, ccu_end = 1.28, 12.70, 10.00
    text(s, 0.38, 1.56, 9.2, 0.22, "端到端关键路径：暴露的通信加在计算后面，完成时刻被推后", size=12, bold=True, color=INK)

    def path_bar(y, label, color, segments):
        text(s, 0.38, y, 0.86, 0.34, label, size=11, bold=True, color=color, anchor=MSO_ANCHOR.MIDDLE)
        x = axis_x
        for w, name, fill in segments:
            chip(s, x, y, w, 0.34, name, fill, WHITE, 10)
            x += w + 0.04
        return x - 0.04

    # 7 segments + 6 gaps fill 1.28 -> 12.70; 4 segments + 3 gaps fill 1.28 -> 10.00
    now_end_drawn = path_bar(1.82, "当前", RED, [
        (1.50, "元数据", RED),
        (1.40, "拉取暴露", RED),
        (1.85, "Linear1", NAVY),
        (1.50, "SwiGLU", GOLD),
        (1.85, "Linear2", NAVY),
        (1.40, "回推暴露", RED),
        (1.68, "尾归约", TEAL),
    ])
    ccu_end_drawn = path_bar(2.22, "假设", TEAL, [
        (1.30, "元数据等待", RED),
        (1.00, "首波拉取", RED),
        (5.05, "Linear1 + SwiGLU + Linear2", NAVY),
        (1.25, "尾归约", TEAL),
    ])
    rect(s, now_end_drawn, 1.78, 0.035, 0.84, RED)
    rect(s, ccu_end_drawn, 1.78, 0.035, 0.84, TEAL)
    text(s, 0.38, 2.62, 8.8, 0.40, "当前完成 = 元数据 + 拉取暴露 + 计算 + 回推暴露 + 尾归约\n假设完成 = 元数据等待 + 首波拉取 + 计算 + 缩短后的尾归约", size=11, color=INK)
    rect(s, ccu_end_drawn, 2.64, now_end_drawn - ccu_end_drawn, 0.32, "F8E8E8")
    text(s, ccu_end_drawn, 2.64, now_end_drawn - ccu_end_drawn, 0.32, "端到端缩短", size=12, bold=True, color=RED, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    text(s, ccu_end_drawn - 0.95, 2.98, 1.05, 0.18, "假设完成", size=10, bold=True, color=TEAL, align=PP_ALIGN.RIGHT)
    text(s, now_end_drawn - 0.95, 2.98, 1.05, 0.18, "当前完成", size=10, bold=True, color=RED, align=PP_ALIGN.RIGHT)

    text(s, 0.38, 3.22, 10.8, 0.20, "通信还在发生，但改到计算旁边，完成时刻跟着关键路径一起前移", size=12, bold=True, color=NAVY)

    def lane(y, name, end):
        text(s, 0.38, y, 0.72, 0.28, name, size=11, bold=True, color=INK, anchor=MSO_ANCHOR.MIDDLE)
        rect(s, axis_x, y, end - axis_x, 0.28, GRAY_BG)

    text(s, 0.38, 3.44, 6.5, 0.18, "当前占用，做到当前完成", size=11, bold=True, color=RED)
    for name, y in (("通信", 3.64), ("AIC", 3.96), ("AIV", 4.28)):
        lane(y, name, now_end_drawn)
    chip(s, 1.28, 3.66, 1.50, 0.24, "元数据", RED, WHITE, 10)
    chip(s, 2.82, 3.66, 1.40, 0.24, "拉取", RED, WHITE, 10)
    chip(s, 7.55, 3.66, 1.40, 0.24, "回推", RED, WHITE, 10)
    chip(s, 1.28, 3.98, 1.50, 0.24, "共享 GEMM", TEAL, WHITE, 10)
    chip(s, 2.82, 3.98, 1.40, 0.24, "等拉取", GOLD, WHITE, 10)
    chip(s, 4.26, 3.98, 4.70, 0.24, "Linear1 / Linear2", NAVY, WHITE, 10)
    chip(s, 9.00, 3.98, 1.50, 0.24, "收尾", NAVY, WHITE, 10)
    chip(s, 1.28, 4.30, 1.50, 0.24, "等元数据", "8A93A0", WHITE, 10)
    chip(s, 2.82, 4.30, 4.70, 0.24, "FP4 / SwiGLU 被通信打断", GOLD, WHITE, 10)
    chip(s, 7.56, 4.30, 5.10, 0.24, "尾归约排在回推之后", TEAL, WHITE, 10)

    text(s, 0.38, 4.64, 6.5, 0.18, "假设占用，做到假设完成", size=11, bold=True, color=TEAL)
    for name, y in (("CCU", 4.84), ("AIC", 5.16), ("AIV", 5.48)):
        lane(y, name, ccu_end_drawn)
    chip(s, 1.28, 4.86, 1.30, 0.24, "元数据", RED, WHITE, 10)
    chip(s, 2.62, 4.86, 3.55, 0.24, "拉取，与计算重叠", RED, WHITE, 10)
    chip(s, 6.21, 4.86, 3.75, 0.24, "回推，与归约重叠", RED, WHITE, 10)
    chip(s, 1.28, 5.18, 1.30, 0.24, "共享 GEMM", TEAL, WHITE, 10)
    chip(s, 2.62, 5.18, 1.00, 0.24, "等首波", GOLD, WHITE, 10)
    chip(s, 3.66, 5.18, 5.05, 0.24, "Linear1 / Linear2 连续", NAVY, WHITE, 10)
    chip(s, 1.28, 5.50, 1.30, 0.24, "本地前缀", GOLD, WHITE, 10)
    chip(s, 2.62, 5.50, 5.05, 0.24, "FP4 / SwiGLU 连续", GOLD, WHITE, 10)
    chip(s, 7.71, 5.50, 2.25, 0.24, "归约提前收尾", TEAL, WHITE, 10)
    rect(s, ccu_end_drawn, 4.84, now_end_drawn - ccu_end_drawn, 0.92, "F4F6F8")
    text(s, ccu_end_drawn + 0.06, 5.02, now_end_drawn - ccu_end_drawn - 0.12, 0.56, "假设方案\n已经结束", size=12, bold=True, color=TEAL, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
    rect(s, now_end_drawn, 3.64, 0.035, 0.92, RED)
    rect(s, ccu_end_drawn, 4.84, 0.035, 0.92, TEAL)

    gains = [
        ("拉取暴露离开关键路径", "下一块拉取与当前 SwiGLU 并行"),
        ("回推暴露离开关键路径", "回推与归约并行，尾归约提前"),
        ("计算量保持原样", "GEMM、SwiGLU、FP4、归约仍由原单元完成"),
    ]
    for i, (title, body) in enumerate(gains):
        x = 0.38 + i * 4.28
        rrect(s, x, 6.08, 4.14, 0.98, WHITE, LINE)
        rect(s, x, 6.08, 0.08, 0.98, TEAL if i < 2 else NAVY)
        text(s, x + 0.18, 6.16, 3.84, 0.28, title, size=13, bold=True, color=INK)
        text(s, x + 0.18, 6.48, 3.84, 0.46, body, size=12, color=MUTED)

    # 10 why
    s = prs.slides.add_slide(blank)
    rect(s, 0, 0, SLIDE_W, SLIDE_H, WHITE)
    chrome(s, 10, total, "哪一段时间能减少，原因是什么", "收益来自把远端读写从 AIV 挪到 CCU，GEMM 与 SwiGLU 的计算量保持不变")
    headers = ["时间段", "当前实现", "CCU 接手后", "能否缩短", "原因"]
    rows = [
        ("元数据", "AIV0 本地计数，并写对端、轮询", "AIV0 只做本地计数前缀，CCU 做远端写和等待", "能", "AIV0 更早进入 FP4 展开，路由 GEMM 少等 AIV"),
        ("Dispatch 拉取", "AIV1 经 UB 从对端读 FP8", "CCU 读对端写入环缓", "能", "拉取与 SwiGLU 并行，AIC 等输入的气泡变短"),
        ("Combine 回推", "AIV1 经 UB 把 BF16 写回源卡", "CCU 写回源卡", "能", "回推与 epilogue、归约分到不同执行单元"),
        ("尾归约", "拉取回推排空后集中做", "更多归约提前完成", "尾段可变短", "归约间隙里不再插入远端读写"),
        ("AIC 空等", "等 AIV0 展开或 AIV1 拉取", "只等数据和权重就绪", "能", "生产者与远端读写分开推进"),
        ("GEMM / SwiGLU", "AIC 与 AIV 计算", "仍由 AIC 与 AIV 计算", "计算量不变", "CCU 只承担内存语义"),
        ("链路传输", "UBMEM 读写对端内存", "仍是 UBMEM 读写", "按原量级保留", "物理搬运仍在；仓内无 CCU 实测"),
    ]
    col_w = [1.7, 2.7, 2.55, 1.7, 3.75]
    x0, y0, rh = 0.38, 1.12, 0.72
    rect(s, x0, y0, sum(col_w), 0.4, NAVY)
    xx = x0
    for w, htxt in zip(col_w, headers):
        text(s, xx + 0.06, y0, w - 0.1, 0.4, htxt, size=11, bold=True, color=WHITE, anchor=MSO_ANCHOR.MIDDLE)
        xx += w
    for r, row in enumerate(rows):
        y = y0 + 0.4 + r * rh
        rect(s, x0, y, sum(col_w), rh, WHITE if r % 2 == 0 else GRAY_BG, LINE, 0.5)
        xx = x0
        for c, (w, val) in enumerate(zip(col_w, row)):
            text(s, xx + 0.06, y, w - 0.1, rh, val, size=10, bold=(c == 0 or c == 3), color=INK, anchor=MSO_ANCHOR.MIDDLE)
            xx += w
    text(s, 0.38, 6.62, 12.5, 0.42, "源码依据：AIV1 主循环依次调用 epilogue、dispatch pull、combine push 和 reduce；AIV0 先做元数据，再在权重展开的 K 循环里做提前归约。", size=12, color=MUTED)

    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()

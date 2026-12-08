#!/usr/bin/env python3
"""Editable slides: KV access affinity, MiniMax prefetch timing, other models, workload mix."""

from __future__ import annotations

from pathlib import Path

from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml import parse_xml
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt


OUT = Path(__file__).resolve().parent / "kv-affinity-workload.pptx"
W, H = 13.333, 7.5
FONT = "Microsoft YaHei"
PAGES = 5

BG = "F4F6F4"
INK = "18201C"
MUTED = "5E6B66"
WHITE = "FFFFFF"
BLACK = "121816"
GREEN = "76B900"
GREEN_DARK = "3E6E00"
GREEN_SOFT = "E7F3D4"
BLUE = "1F6F8B"
BLUE_SOFT = "E3F1F6"
ORANGE = "C85B22"
ORANGE_SOFT = "FDE8D8"
GOLD = "8A6A12"
GOLD_SOFT = "FBF3D8"
LINE = "D5DBD6"
NAVY = "18344D"


def rgb(value: str) -> RGBColor:
    return RGBColor(int(value[:2], 16), int(value[2:4], 16), int(value[4:], 16))


def style_run(run, size: float, color: str, bold: bool = False):
    run.font.name = FONT
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = rgb(color)


def text(slide, x, y, w, h, value, size=12, color=INK, bold=False, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP):
    box = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = box.text_frame
    tf.clear()
    tf.word_wrap = True
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for margin in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, margin, Emu(0))
    for i, line_value in enumerate(str(value).split("\n")):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.space_before = Pt(0)
        p.space_after = Pt(0)
        p.line_spacing = 1.0
        run = p.add_run()
        run.text = line_value
        style_run(run, size, color, bold)
    return box


def rect(slide, x, y, w, h, fill=WHITE, line=None, radius=0.06, line_width=1.0):
    shape = slide.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.adjustments[0] = radius
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    if line:
        shape.line.color.rgb = rgb(line)
        shape.line.width = Pt(line_width)
    else:
        shape.line.fill.background()
    return shape


def plain(slide, x, y, w, h, fill):
    shape = slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    shape.fill.solid()
    shape.fill.fore_color.rgb = rgb(fill)
    shape.line.fill.background()
    return shape


def set_cell_border(cell, color=LINE):
    tc_pr = cell._tc.get_or_add_tcPr()
    ns = "http://schemas.openxmlformats.org/drawingml/2006/main"
    for edge in ("lnL", "lnR", "lnT", "lnB"):
        for child in list(tc_pr):
            if child.tag == qn(f"a:{edge}"):
                tc_pr.remove(child)
        tc_pr.append(
            parse_xml(
                f'<a:{edge} xmlns:a="{ns}" w="6350" cap="flat" cmpd="sng" algn="ctr">'
                f'<a:solidFill><a:srgbClr val="{color}"/></a:solidFill></a:{edge}>'
            )
        )


def add_table(slide, x, y, widths, rows, heights, kinds, size=11):
    shape = slide.shapes.add_table(len(rows), len(widths), Inches(x), Inches(y), Inches(sum(widths)), Inches(sum(heights)))
    table = shape.table
    for i, width in enumerate(widths):
        table.columns[i].width = Inches(width)
    styles = {
        "head": (NAVY, WHITE, True),
        "body": (WHITE, INK, False),
        "alt": ("F3F6F4", INK, False),
        "note": (GOLD_SOFT, INK, False),
    }
    for r, (values, height, kind) in enumerate(zip(rows, heights, kinds)):
        table.rows[r].height = Inches(height)
        fill, fg, bold = styles[kind]
        for c, value in enumerate(values):
            cell = table.cell(r, c)
            cell.fill.solid()
            cell.fill.fore_color.rgb = rgb(fill)
            cell.margin_left = Inches(0.06)
            cell.margin_right = Inches(0.05)
            cell.margin_top = Inches(0.03)
            cell.margin_bottom = Inches(0.03)
            cell.vertical_anchor = MSO_ANCHOR.MIDDLE
            tf = cell.text_frame
            tf.clear()
            tf.word_wrap = True
            for i, line_value in enumerate(str(value).split("\n")):
                p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
                p.alignment = PP_ALIGN.LEFT
                p.space_before = Pt(0)
                p.space_after = Pt(0)
                run = p.add_run()
                run.text = line_value
                style_run(run, size, fg if kind == "head" or c else NAVY, bold or c == 0)
            set_cell_border(cell)
    return shape


def chrome(slide, page, title, subtitle):
    slide.background.fill.solid()
    slide.background.fill.fore_color.rgb = rgb(BG)
    plain(slide, 0, 0, W, 0.08, GREEN)
    text(slide, 0.36, 0.16, 11.4, 0.36, title, 24, BLACK, True)
    text(slide, 0.38, 0.54, 11.2, 0.26, subtitle, 12, MUTED)
    text(slide, 11.55, 0.20, 1.4, 0.24, f"{page} / {PAGES}", 11, MUTED, True, PP_ALIGN.RIGHT)


def footer(slide, source):
    plain(slide, 0.36, 7.22, 12.6, 0.01, LINE)
    text(slide, 0.36, 7.26, 12.6, 0.18, source, 9, MUTED)


def slide_media(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, 1, "KV 存储的访存亲和：粒度要能喂饱介质", "打满带宽看的是单次有效字节和在途请求，不是标称峰值")
    cards = [
        (BLUE, BLUE_SOFT, "HBM", "数百字节起，并要高并发", "片上突发大约 32–128 B，只达到事务下限。KV 宜按连续 token 页装载，单次合并到数百字节以上，同时维持大量在途读。", "MLA 一条 latent 约 576 B，连续时能喂饱 HBM。逐 token 散点会拆掉合并。"),
        (ORANGE, ORANGE_SOFT, "DDR", "数 KB 以上的连续块", "DRAM 突发约 64 B。真正限制通常在 CPU 到 GPU 的 PCIe 或 CXL：每次传输都有启动成本。", "按页搬 KV，单次宜在数 KB 到数十 KB。256 B 的随机读会被启动开销吃掉。"),
        (GREEN_DARK, GREEN_SOFT, "SSD", "最小 4 KiB，还要高队列深度", "NVMe 按 4 KiB 页服务。小于一页的逻辑读仍占用整页。单次随机读约数十微秒，串行会直接露出。", "一个 KV 单元对齐一页，多页合并成一批提交。顺序大块或高队列深度才能接近盘的带宽。"),
    ]
    for i, (accent, fill, name, rule, why, kv) in enumerate(cards):
        x = 0.32 + i * 4.30
        rect(slide, x, 1.02, 4.12, 4.85, fill, None, 0.05)
        plain(slide, x, 1.02, 4.12, 0.10, accent)
        text(slide, x + 0.18, 1.26, 3.76, 0.34, name, 22, accent, True)
        text(slide, x + 0.18, 1.68, 3.76, 0.58, rule, 15, BLACK, True)
        text(slide, x + 0.18, 2.40, 3.76, 0.28, "介质约束", 12, accent, True)
        text(slide, x + 0.18, 2.70, 3.76, 1.35, why, 13, INK)
        text(slide, x + 0.18, 4.15, 3.76, 0.28, "放 KV 时的亲和要求", 12, accent, True)
        text(slide, x + 0.18, 4.45, 3.76, 1.15, kv, 13, INK)
    rect(slide, 0.32, 6.05, 12.68, 1.02, BLACK, None, 0.05)
    text(slide, 0.52, 6.18, 12.28, 0.76, "共同条件：在途有效字节 ≥ 带宽 × 访问延迟。\nHBM 靠短延迟上的高并发，DDR 靠跨设备的大块，SSD 先把每次读补满 4 KiB，再把多页叠进同一批。", 15, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "粒度是介质事务的下限。具体带宽随器件变化，亲和要求不随某一张卡的标称峰值改变。")


def slide_minimax(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, 2, "MiniMax：把模型的选择单位定成 SSD 的一页", "模型设计决定访存粒度；索引和热块仍留在 HBM")
    rect(slide, 0.32, 1.02, 8.15, 4.55, WHITE, LINE, 0.05)
    text(slide, 0.50, 1.16, 7.8, 0.28, "一条共享 KV 如何变成一次 4 KiB 读", 15, BLACK, True)
    steps = [
        (BLUE, "128 个 head", "共用 1 条\n256 维向量"),
        (ORANGE, "FP8", "256 维 × 1 B\n= 256 B/token"),
        (GREEN_DARK, "16 token", "16 × 256 B\n= 4096 B"),
        (NAVY, "NVMe", "恰好 1 页\n1 次 SSD 读"),
    ]
    for i, (color, title, body) in enumerate(steps):
        x = 0.50 + i * 2.00
        rect(slide, x, 1.64, 1.72, 1.55, color, None, 0.08)
        text(slide, x + 0.06, 1.74, 1.60, 0.28, title, 13, WHITE, True, PP_ALIGN.CENTER)
        text(slide, x + 0.06, 2.12, 1.60, 0.88, body, 14, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
        if i < 3:
            text(slide, x + 1.72, 2.18, 0.28, 0.32, "→", 16, GREEN_DARK, True, PP_ALIGN.CENTER)
    text(slide, 0.52, 3.38, 7.75, 1.95, "前 64 维做 RoPE key，后 192 维直接复用为 value，不再存第二份。\nindexer 也按 16 token 选块，Top-128 块。选中一块、缓存缺失，就对应一次对齐的 4 KiB 读。\n索引另做 4 合 1 和 FP4，约 18 B/token/层，整份留在 HBM，不走 SSD。", 14, INK)
    rect(slide, 8.65, 1.02, 4.35, 4.55, GREEN_SOFT, None, 0.05)
    text(slide, 8.85, 1.18, 4.0, 0.30, "模型侧留下的边界", 15, GREEN_DARK, True)
    points = [
        ("历史主 KV", "可按 4 KiB 页放到 SSD"),
        ("压缩索引", "留在 HBM，选块不读盘"),
        ("sink / 最新 token", "钉在 HBM，页未写满"),
        ("第 0、1 层", "没有预取窗口，KV 留在 HBM"),
    ]
    for i, (name, body) in enumerate(points):
        y = 1.64 + i * 0.92
        text(slide, 8.88, y, 3.9, 0.26, name, 14, GREEN_DARK, True)
        text(slide, 8.88, y + 0.28, 3.9, 0.42, body, 13, INK)
    rect(slide, 0.32, 5.75, 12.68, 1.32, BLACK, None, 0.05)
    text(slide, 0.52, 5.90, 12.28, 1.02, "这是模型结构和 SSD 页长的对齐，不是运行时再把散点 KV 拼起来。\n16 token、MQA、FP8、4 KiB 页各自都已常见；把四者收成“选中一块 = 一次读”是 MFlashKV 的设计。", 16, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "出处：MiniMax，MFlashKV 技术报告，2026。共享 KV 为 256 维 FP8；16 × 256 B = 4096 B。")


def slide_others(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, 3, "其他模型：稀疏粒度多数仍小于 SSD 页", "判断标准是一次选择能否喂饱介质，不是有没有稀疏注意力")
    rows = [
        ["模型", "选择粒度", "一次主 KV", "对打满带宽", "实际做了什么"],
        ["DeepSeek-V3.2\nDSA", "1 个 token", "约 576 B\nlatent", "可合并后喂 HBM。\n远小于 SSD 4 KiB", "小索引扫全历史，主注意力只读 top-k token，减少 HBM 读量"],
        ["DeepSeek-V4\n/4.1 CSA", "约 4 token\n压成 1 条", "约 584 B/条\nvLLM 口径", "条目仍小于 4 KiB。\nGPU 逻辑页约 37 KB", "连续压缩缩短索引；近期走滑动窗口。分页是框架为 HBM 管理而做"],
        ["DeepSeek-V4\nHCA", "约 128 token\n压成 1 条", "仍是一条\n数百字节记录", "随机次数更少，\n仍不对齐 SSD 页", "高压缩层降低保存量和扫描长度"],
        ["GLM-5", "1 个 token", "逐 token KV，\n未见 4 KiB 对齐", "散点读，和 DSA 同类", "学习型稀疏注意力，减少主注意力读取的 token 数"],
        ["Kimi K3.1\nPro", "1 个 token\nTop-2048", "索引 132 B\nlatent 576 B", "稀疏主读打不满 SSD。\n128 token 页利于 HBM", "小索引顺序扫描；多层 KV 打进同一 block，便于整块 RDMA"],
    ]
    kinds = ["head"] + ["body" if i % 2 == 0 else "alt" for i in range(5)]
    heights = [0.42, 0.78, 0.86, 0.78, 0.78, 0.86]
    add_table(slide, 0.28, 1.00, [1.70, 1.55, 1.70, 2.15, 5.35], rows, heights, kinds, 11)
    rect(slide, 0.28, 6.05, 12.76, 1.02, GOLD_SOFT, None, 0.05)
    text(slide, 0.48, 6.16, 12.36, 0.80, "vLLM 的 256 token 逻辑页、Kimi 的 128 token 页，服务的是 GPU 分配和整块搬运。\n它们不改变稀疏选择本身：被选中的单元仍是一条 token 或一条压缩记录。", 14, INK, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "出处：MFlashKV 报告对 V3.2、GLM-5、M3 的归类；vLLM DeepSeek-V4 KV 布局；vLLM 2026-11-04 Kimi K3.1 Pro 说明。")


def slide_workloads(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, 4, "负载占比：token 和请求不是同一套数", "没有公开统计把七类负载放进同一口径；下表只保留能对上的出处")
    rows = [
        ["负载", "特征", "请求占比", "token 占比", "出处"],
        ["普通使用\n短对话", "单次短，整段 KV\n通常进得了 HBM", "58.6%", "27.9%", "Model Season\n截至 2026-12-05 的 7 天\nGeneral use"],
        ["数据、分类\n抽取", "请求多，单次短\n以 Prefill 为主", "17.0%", "7.2%", "同上，Data"],
        ["编程", "代码生成、调试\n文件和命令", "10.5%", "31.2%", "同上，Code。OpenRouter\n2025 年编程 token\n约 11% 升至 50% 以上"],
        ["代理工具\n循环", "多步、重发长上下文\n含各种长度", "13.9%", "33.8%", "同上，Agents。另：OpenRouter\nkey 口径 2026-10 为 76%\n2025-09 前后为 8%"],
        ["长会话编程\n代理样本", "中位输入 7万–14万\n输出中位几百 token", "样本内\n100K+ 约 39%–50%", "样本内 100K+\n占输入 token 大部分", "AVELIN 2026-10；\nStandard Compute；\nSemiAnalysis Claude Code"],
    ]
    kinds = ["head", "body", "alt", "body", "alt", "note"]
    heights = [0.36, 0.82, 0.78, 0.86, 0.92, 0.92]
    add_table(slide, 0.22, 0.96, [1.55, 2.15, 1.85, 2.35, 4.55], rows, heights, kinds, 10)
    footer(slide, "OpenRouter 与 Model Season 分类不同，不能相加。消费端 ChatGPT 不在这些网关里。长文档 RAG、跨用户共享前缀无单独全网占比。")


def slide_prefetch(prs):
    slide = prs.slides.add_slide(prs.slide_layouts[6])
    chrome(slide, 5, "提前 1.5 层确定块号，读盘落在前一层计算里", "第 ℓ 层的 Top-k 来自第 ℓ-2 层 MoE 之前的残差，Attention 直接使用")

    rect(slide, 0.28, 0.96, 8.55, 3.55, WHITE, LINE, 0.04)
    text(slide, 0.44, 1.06, 4.2, 0.24, "时序", 13, BLACK, True)
    labels = [(1.42, "ℓ-2"), (2.22, "ℓ-1"), (3.02, "ℓ")]
    for y, name in labels:
        text(slide, 0.42, y, 0.55, 0.48, name, 13, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)

    # ℓ-2: attention, then MoE overlapped with selection
    rect(slide, 1.05, 1.42, 1.70, 0.48, BLUE, None, 0.08)
    text(slide, 1.05, 1.42, 1.70, 0.48, "Attention", 11, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    rect(slide, 2.85, 1.42, 2.55, 0.48, ORANGE, None, 0.08)
    text(slide, 2.85, 1.42, 2.55, 0.48, "MoE  ∥  选出 ℓ 的块号", 11, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)

    # ℓ-1: full layer; fetch is the short bar inside the same window
    rect(slide, 1.05, 2.22, 5.55, 0.48, "D9E4EA", None, 0.08)
    text(slide, 1.12, 2.22, 2.3, 0.48, "整层计算  812 μs", 12, NAVY, True, anchor=MSO_ANCHOR.MIDDLE)
    rect(slide, 1.05, 2.78, 0.94, 0.22, GREEN, None, 0.1)
    text(slide, 2.05, 2.74, 2.4, 0.28, "SSD 读 137 μs", 11, GREEN_DARK, True, anchor=MSO_ANCHOR.MIDDLE)

    # ℓ: attention starts after the window
    rect(slide, 6.70, 3.02, 1.85, 0.48, GREEN_DARK, None, 0.08)
    text(slide, 6.70, 3.02, 1.85, 0.48, "Attention 用 KV", 11, WHITE, True, PP_ALIGN.CENTER, MSO_ANCHOR.MIDDLE)
    text(slide, 1.05, 3.58, 7.5, 0.72, "选块窗口 = 第 ℓ-2 层的 MoE。\n取数窗口 = 第 ℓ-1 层整层。第 ℓ 层 Attention 开始前，缺页必须已经在 HBM。", 12, INK)

    rect(slide, 9.00, 0.96, 4.02, 3.55, GREEN_SOFT, None, 0.04)
    text(slide, 9.16, 1.08, 3.7, 0.24, "盖住的条件", 13, GREEN_DARK, True)
    text(slide, 9.16, 1.40, 3.7, 2.85, "可用时间\n= MoE(ℓ-2) + 整层(ℓ-1)\n\n选块时间 ≤ MoE(ℓ-2)\n读盘时间 ≤ 整层(ℓ-1)\n\n晚到的读只会推迟 Attention，不会丢掉已选中的块。", 13, INK)

    rect(slide, 0.28, 4.66, 12.74, 2.40, WHITE, LINE, 0.04)
    text(slide, 0.46, 4.76, 8.0, 0.24, "定长计算：一批 64 个 4 KiB 页", 14, BLACK, True)
    text(slide, 0.46, 5.10, 6.3, 1.75, "字节 = 64 × 4096 = 262144 B = 256 KiB\n远端一批完成 = 137 μs\n前一层计算 = 812 μs\n剩余 = 812 − 137 = 675 μs\n137 / 812 = 17%，读盘只占这一层的约六分之一。", 14, INK)
    rect(slide, 7.05, 5.08, 5.7, 1.75, BLACK, None, 0.05)
    text(slide, 7.25, 5.20, 5.3, 1.50, "同一 16 块若逐个读完，P50 是 802 μs，\n812 − 802 = 10 μs，前一层几乎被读盘占满。\n所以要盖住开销，块号必须提前确定，\n并且 64 页作为一批提交。", 14, WHITE, True, anchor=MSO_ANCHOR.MIDDLE)
    footer(slide, "出处：MFlashKV 技术报告表 1 与第 4.2 节。137 μs 是远端 64 块一批的 P50；812 μs 是对照用的单层 Decode 时间；802 μs 是 16 块串行完成的 P50。")


def build():
    prs = Presentation()
    prs.slide_width = Inches(W)
    prs.slide_height = Inches(H)
    prs.core_properties.title = "KV 访存亲和与负载占比"
    prs.core_properties.subject = "HBM、DDR、SSD 的粒度要求，MiniMax 与其他模型，以及公开负载占比"
    prs.core_properties.author = "Cursor"
    slide_media(prs)
    slide_minimax(prs)
    slide_others(prs)
    slide_workloads(prs)
    slide_prefetch(prs)
    prs.save(OUT)
    print(OUT)


if __name__ == "__main__":
    build()

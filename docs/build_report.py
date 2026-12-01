"""生成实验报告 DOCX。运行：python docs/build_report.py"""

from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor

ROOT = Path(__file__).resolve().parents[1]
DOCS = ROOT / "docs"
REPO = "https://github.com/hulong877-eng/ddxplus-knowledge-lab"

BODY_FONT = "宋体"
HEAD_FONT = "黑体"
MONO_FONT = "Consolas"
INK = RGBColor(0x1F, 0x29, 0x3D)
MUTED = RGBColor(0x66, 0x70, 0x85)
ACCENT = RGBColor(0x3F, 0x3A, 0xC9)


def set_run_font(run, name, size, bold=False, color=INK):
    run.font.name = name
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.color.rgb = color
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def style_document(doc):
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    for attr in ("top_margin", "bottom_margin"):
        setattr(section, attr, Cm(2.4))
    for attr in ("left_margin", "right_margin"):
        setattr(section, attr, Cm(2.6))

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = INK
    normal._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), BODY_FONT)
    normal.paragraph_format.line_spacing = 1.5
    normal.paragraph_format.space_after = Pt(3)

    for name, size, before, after in [
        ("Heading 1", 16, 16, 8),
        ("Heading 2", 13, 12, 5),
        ("Heading 3", 11.5, 8, 4),
    ]:
        style = doc.styles[name]
        style.font.name = HEAD_FONT
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.color.rgb = INK
        style._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), HEAD_FONT)
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)
        style.paragraph_format.keep_with_next = True


def para(doc, text, indent=True, size=10.5, bold=False, color=INK,
         align=WD_ALIGN_PARAGRAPH.JUSTIFY, space_after=3):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_after = Pt(space_after)
    if indent:
        p.paragraph_format.first_line_indent = Pt(size * 2)
    set_run_font(p.add_run(text), BODY_FONT, size, bold=bold, color=color)
    return p


def heading(doc, text, level=1):
    p = doc.add_heading(level=level)
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    run = p.add_run(text)
    set_run_font(run, HEAD_FONT, {1: 16, 2: 13, 3: 11.5}[level], bold=True)
    # 标题下方细线，仅一级标题。
    if level == 1:
        pPr = p._p.get_or_add_pPr()
        borders = OxmlElement("w:pBdr")
        bottom = OxmlElement("w:bottom")
        bottom.set(qn("w:val"), "single")
        bottom.set(qn("w:sz"), "6")
        bottom.set(qn("w:space"), "4")
        bottom.set(qn("w:color"), "C9CFEA")
        borders.append(bottom)
        pPr.append(borders)
    return p


def shade(element, fill):
    pPr = element.get_or_add_pPr() if hasattr(element, "get_or_add_pPr") else element
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)
    pPr.append(shd)


def code_block(doc, text, size=8.5):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.3)
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.keep_together = True
    shade(p._p, "F4F6FB")
    lines = text.strip("\n").splitlines()
    for i, line in enumerate(lines):
        run = p.add_run(line)
        set_run_font(run, MONO_FONT, size, color=RGBColor(0x23, 0x2B, 0x45))
        run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), "宋体")
        if i < len(lines) - 1:
            run.add_break()
    return p


def caption(doc, text):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(8)
    set_run_font(p.add_run(text), BODY_FONT, 9, color=MUTED)


def figure(doc, name, width_cm, cap):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(0)
    p.add_run().add_picture(str(DOCS / name), width=Cm(width_cm))
    caption(doc, cap)


def set_cell(cell, text, bold=False, size=9, align=WD_ALIGN_PARAGRAPH.CENTER,
             fill=None, color=INK):
    cell.text = ""
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.15
    set_run_font(p.add_run(str(text)), BODY_FONT, size, bold=bold, color=color)
    if fill:
        tcPr = cell._tc.get_or_add_tcPr()
        shd = OxmlElement("w:shd")
        shd.set(qn("w:val"), "clear")
        shd.set(qn("w:color"), "auto")
        shd.set(qn("w:fill"), fill)
        tcPr.append(shd)


def make_table(doc, headers, rows, widths=None, caption_text=None, body_left=False):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    for i, head in enumerate(headers):
        set_cell(table.rows[0].cells[i], head, bold=True, fill="EEF1FB", size=9)
    for row in rows:
        cells = table.add_row().cells
        for i, value in enumerate(row):
            align = WD_ALIGN_PARAGRAPH.LEFT if (body_left or i == 0) else WD_ALIGN_PARAGRAPH.CENTER
            set_cell(cells[i], value, bold=(i == 0 and len(headers) > 2), size=9, align=align)
    if widths:
        tblPr = table._tbl.tblPr
        layout = OxmlElement("w:tblLayout")
        layout.set(qn("w:type"), "fixed")
        tblPr.append(layout)
        for i, width in enumerate(widths):
            table.columns[i].width = Cm(width)
            for cell in table.columns[i].cells:
                cell.width = Cm(width)
    if caption_text:
        caption(doc, caption_text)
    else:
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    return table


def hyperlink(paragraph, url, text, size=10.5):
    part = paragraph.part
    r_id = part.relate_to(
        url,
        "http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink",
        is_external=True,
    )
    hyperlink = OxmlElement("w:hyperlink")
    hyperlink.set(qn("r:id"), r_id)
    new_run = OxmlElement("w:r")
    rPr = OxmlElement("w:rPr")
    color = OxmlElement("w:color")
    color.set(qn("w:val"), "3F3AC9")
    underline = OxmlElement("w:u")
    underline.set(qn("w:val"), "single")
    rFonts = OxmlElement("w:rFonts")
    rFonts.set(qn("w:ascii"), "Consolas")
    rFonts.set(qn("w:hAnsi"), "Consolas")
    size_el = OxmlElement("w:sz")
    size_el.set(qn("w:val"), str(int(size * 2)))
    for el in (rFonts, color, underline, size_el):
        rPr.append(el)
    new_run.append(rPr)
    t = OxmlElement("w:t")
    t.text = text
    new_run.append(t)
    hyperlink.append(new_run)
    paragraph._p.append(hyperlink)


def add_footer(doc):
    section = doc.sections[0]
    p = section.footer.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("人工智能导论实验报告 · 寇福龙 · 第 "), BODY_FONT, 8.5, color=MUTED)
    run = p.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = "PAGE"
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.append(fld_begin)
    run._r.append(instr)
    run._r.append(fld_end)
    set_run_font(run, BODY_FONT, 8.5, color=MUTED)
    set_run_font(p.add_run(" 页"), BODY_FONT, 8.5, color=MUTED)


def build():
    doc = Document()
    style_document(doc)
    add_footer(doc)

    # ---------------- 封面标题 ----------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(28)
    p.paragraph_format.space_after = Pt(6)
    set_run_font(p.add_run("人工智能导论实验报告"), HEAD_FONT, 22, bold=True)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    set_run_font(p.add_run("基于贝叶斯网络与 ID3 决策树的疾病诊断系统"), HEAD_FONT, 15,
                 bold=True, color=ACCENT)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run("姓名：寇福龙    学号：24050211"), BODY_FONT, 10.5, color=MUTED)
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    set_run_font(p.add_run("课程：人工智能导论    日期：2026 年 12 月"), BODY_FONT, 10.5, color=MUTED)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(4)
    p.paragraph_format.space_after = Pt(14)
    set_run_font(p.add_run("GitHub 仓库："), BODY_FONT, 10.5, color=MUTED)
    hyperlink(p, REPO, REPO, size=10)

    # ---------------- 摘要 ----------------
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
    p.paragraph_format.space_after = Pt(3)
    set_run_font(p.add_run("摘  要"), HEAD_FONT, 12, bold=True)
    para(doc,
         "本实验围绕知识表达与概率推理，使用 DDXPlus 呼吸道病例子集，从零实现了一个疾病诊断系统："
         "一套以疾病为根节点、16 个二元证据为子节点的贝叶斯网络，以及一棵以信息增益为分裂准则的 ID3 决策树。"
         "系统包含 Python 命令行、变量消元精确推理、预剪枝与 IF–THEN 规则导出、留出集评估，"
         "并用纯前端技术实现了可交互的诊断工作台。在 1,000 例留出集上，贝叶斯网络准确率为 97.80%，"
         "预剪枝决策树为 85.80%，未剪枝决策树为 96.50%。实验进一步比较了两种知识表示在概率更新、"
         "缺失证据处理和可解释性上的差异：贝叶斯网络把“不知道”当作求和消元，结论更稳健；"
         "决策树把“不知道”当作无法分支并回退到多数类，可读性强但对根节点证据非常敏感。")

    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(4)
    set_run_font(p.add_run("关键词："), BODY_FONT, 10.5, bold=True)
    set_run_font(p.add_run("知识表达；贝叶斯网络；变量消元；ID3 决策树；DDXPlus；疾病诊断"),
                 BODY_FONT, 10.5)

    # ---------------- 1 实验目的 ----------------
    heading(doc, "1  实验目的")
    for text in [
        "（1）理解知识表达的两种典型形式：以概率图模型表示不确定知识，以决策树/产生式规则表示判别知识，"
        "并能说清二者在“存什么、算什么、怎么解释”上的差别。",
        "（2）不依赖机器学习库，从零实现贝叶斯网络的参数估计与变量消元推理，以及 ID3 决策树的熵、"
        "信息增益、递归建树、预剪枝、预测与规则导出。",
        "（3）在 DDXPlus 疾病诊断任务上完成训练、推理、评估和可视化，比较两种模型的准确率、"
        "混淆矩阵、缺失证据行为与可解释性。",
        "（4）完成一个可运行、可复现、可开源的项目：命令行工具、离线 HTML 报告、交互式 Web 工作台、"
        "单元测试与实验文档。",
    ]:
        para(doc, text)

    # ---------------- 2 实验环境 ----------------
    heading(doc, "2  实验环境")
    make_table(
        doc,
        ["项目", "配置"],
        [
            ["操作系统", "Windows 11"],
            ["Python", "3.11.0（CPython）"],
            ["第三方依赖", "无，算法与报告生成仅使用 Python 标准库"],
            ["浏览器", "Microsoft Edge（交互工作台与 HTML 报告）"],
            ["代码规模", "Python + 前端核心代码约 1,030 行"],
            ["数据文件", "data/ddxplus.js，约 68 KB"],
        ],
        widths=[4.0, 11.0],
        caption_text="表 1  实验环境",
    )
    para(doc, "所有实验数字均可由仓库根目录的 run_all.ps1 重新生成；单元测试使用 "
              "python -B -m unittest discover -s tests -v 运行，共 7 项，覆盖数据形状、CPT 归一化、"
              "消元顺序无关性、树规模、缺失值回退与准确率下限。")

    # ---------------- 3 数据与知识表示 ----------------
    heading(doc, "3  数据集与知识表示")

    heading(doc, "3.1  数据集", level=2)
    para(doc, "实验使用课程提供的 DDXPlus 呼吸道子集。原始 DDXPlus 是用于自动诊断研究的合成病例数据集，"
              "本子集保留了 5 种上呼吸道/肺部疾病、16 个二元症状与风险因素，以及年龄和性别。"
              "训练集 4,000 例、测试集 1,000 例，每种疾病各 800/200 例，类别严格均衡。"
              "因此训练集的类别比例不能用于估计真实发病率，先验均为 0.2。")
    make_table(
        doc,
        ["疾病代码", "中文名称", "训练集", "测试集"],
        [
            ["urti", "上呼吸道感染", "800", "200"],
            ["bron", "支气管炎", "800", "200"],
            ["pneu", "肺炎", "800", "200"],
            ["flu", "流感", "800", "200"],
            ["sinu", "过敏性鼻窦炎", "800", "200"],
            ["合计", "—", "4,000", "1,000"],
        ],
        widths=[3.4, 5.6, 3.0, 3.0],
        caption_text="表 2  五类疾病的样本分布",
    )
    para(doc, "每条原始记录为 [年龄, 性别, 疾病索引, 位掩码]。位掩码的第 i 位对应第 i 个证据，"
              "用 (mask >> i) & 1 即可解码；年龄被离散化为“未成年 / 18–39 / 40–64 / 65+”，"
              "以适配 ID3 的离散分支。预测时模型只接收特征 x，真实标签 label 仅在评估阶段使用，"
              "避免标签泄漏。")

    heading(doc, "3.2  贝叶斯网络：用概率表表达不确定知识", level=2)
    para(doc, "本实验采用与课程一致的星形朴素贝叶斯结构：疾病节点 Disease 是唯一父节点，"
              "16 个证据节点 E_181…E_41 都以 Disease 为父节点，给定疾病后证据条件独立。"
              "联合分布因此分解为：")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("P(D, e₁, …, e₁₆) = P(D) · ∏ᵢ P(eᵢ | D)"), MONO_FONT, 11,
                 color=ACCENT)
    para(doc, "每个条件概率表（CPT）都用训练计数加拉普拉斯平滑估计，α = 1：")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("P(eᵢ = 1 | D = d) = (N(eᵢ = 1, d) + α) / (N(d) + 2α)"), MONO_FONT, 10.5,
                 color=ACCENT)
    para(doc, "平滑避免了“训练集中某症状从未与某疾病同时出现”导致整个联合概率归零的问题。"
              "网络共有 165 个可学习数值：5 个先验 + 16 × 5 × 2 个似然。表 3 给出部分估计结果。")
    make_table(
        doc,
        ["疾病", "咳嗽", "咽痛", "呼吸困难", "COPD 史", "吸烟"],
        [
            ["上呼吸道感染", "0.671", "0.773", "0.001", "0.001", "0.567"],
            ["支气管炎", "0.867", "0.478", "0.574", "0.798", "0.605"],
            ["肺炎", "0.813", "0.001", "0.693", "0.733", "0.637"],
            ["流感", "0.822", "0.531", "0.001", "0.001", "0.778"],
            ["过敏性鼻窦炎", "0.678", "0.001", "0.001", "0.001", "0.001"],
        ],
        widths=[3.8, 2.4, 2.4, 2.8, 2.4, 2.4],
        caption_text="表 3  部分证据的 P(证据 = 是 | 疾病) 估计值（α = 1）",
    )
    para(doc, "这些数字符合医学直觉：COPD 史与呼吸困难几乎只出现在支气管炎/肺炎中，"
              "而咳嗽在五类疾病中都较常见，区分度较低。后验推理时，观测到的证据提供似然，"
              "未观测的证据不参与乘积，而是对其所有取值求和，这正是变量消元要解决的问题。")

    heading(doc, "3.3  ID3 决策树：用判别规则表达知识", level=2)
    para(doc, "决策树把知识表示为一组嵌套判断。每个内部节点选择一个特征提问，分支对应该特征的取值，"
              "叶节点给出类别。训练时以信息熵衡量节点纯度：")
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_run_font(p.add_run("H(D) = −∑ₖ pₖ log₂ pₖ        Gain(D, A) = H(D) − ∑ᵥ (|Dᵥ| / |D|) · H(Dᵥ)"),
                 MONO_FONT, 10.5, color=ACCENT)
    para(doc, "在每个节点枚举剩余特征，选择信息增益最大且满足预剪枝条件的分裂；"
              "若节点已纯净、达到最大深度、或没有合格分裂，则成为叶节点。叶节点保存多数类、"
              "类别计数与覆盖样本数，可导出为 IF–THEN 规则。")
    para(doc, "缺失值处理是本实验与贝叶斯网络对比的关键：预测时若当前特征未观测，或训练中没见过该取值，"
              "就停止下探，返回当前节点的多数类，并在路径中标记 fallback。"
              "这与贝叶斯网络“对未知变量求和”的语义不同，后文会用同一病例直观展示。"
              "本实验默认超参数为最大深度 4、最小叶样本数 8，并保留一棵不限制深度/叶样本的对照树。")

    # ---------------- 4 系统实现 ----------------
    heading(doc, "4  系统设计与实现")

    heading(doc, "4.1  模块划分", level=2)
    make_table(
        doc,
        ["模块", "职责"],
        [
            ["data.py", "解析 ddxplus.js，位掩码解码，年龄分箱，返回 train/test/features/labels"],
            ["bayes.py", "估计 CPT；因子 restrict / multiply / sum_out；变量消元 infer；返回消元 trace"],
            ["tree.py", "熵与信息增益；ID3 递归建树；预测与缺失回退；规则与树规模统计"],
            ["run.py", "命令行入口；单病例解释；留出集评估与混淆矩阵；HTML 报告渲染"],
            ["export_model.py", "把 CPT、树和示例病例导出为 web/model.js"],
            ["web/", "纯前端交互工作台：三态证据输入、后验条、判定路径、规则表"],
            ["tests/", "7 项单元测试，覆盖关键性质与指标"],
        ],
        widths=[3.6, 12.2],
        caption_text="表 4  系统模块划分",
        body_left=True,
    )

    heading(doc, "4.2  变量消元", level=2)
    para(doc, "推理把每个 CPT 看成一个因子 (scope, table)：scope 是变量顺序，table 以同序取值为键。"
              "算法分三步：先用 restrict 把证据列固定并删除；对每个隐藏变量，只取出包含它的因子相乘，"
              "再对该变量求和；最后只剩查询变量 Disease，归一化即得后验。核心循环如下：")
    code_block(doc, """factors = [restrict(node["parents"] + (key,), node["cpt"], evidence)
           for key, node in network.items()]
for variable in hidden:
    bucket = [f for f in factors if variable in f[0]]
    product = reduce(multiply, bucket)
    scope, table = sum_out(product, variable)
    factors = [f for f in factors if variable not in f[0]]
    factors.append((scope, table))
_, final = reduce(multiply, factors)
posterior = {v: final[(v,)] / sum(final.values()) for v in labels}
""")
    para(doc, "实现中有两个容易出错的细节：一是 multiply 必须按变量名对齐两张因子的列，"
              "不能假设顺序一致；二是 sum_out 后要把去掉该变量后“撞车”的行相加，而不是丢弃。"
              "函数同时记录每一步的输入 scope、乘积行数和输出表，写入 HTML 报告，"
              "让“为什么得到这个后验”可以被逐步检查。")

    heading(doc, "4.3  ID3 建树与规则导出", level=2)
    para(doc, "build_tree 用内嵌的 grow 递归：先统计当前子集的类别分布与多数类，"
              "达到停止条件就返回叶节点；否则遍历候选特征，计算信息增益，"
              "并要求分裂后每个分支样本数不少于 min_leaf。已用过的特征从该路径的候选集合中移除，"
              "避免同一路径重复提问。")
    code_block(doc, """best_gain = 1e-9
for feature in available:
    gain, groups = score_split(subset, feature)
    if len(groups) > 1 and min(map(len, groups.values())) >= min_leaf and gain > best_gain:
        best_gain, best = gain, (feature, groups)
if best is None:
    return node
feature, groups = best
remaining = [k for k in available if k != feature]
node.update(feature=feature, gain=best_gain,
            children={v: grow(g, remaining, depth + 1) for v, g in groups.items()})
""")
    para(doc, "预测函数沿树下行，遇到缺失值即回退；规则函数遍历所有叶子，"
              "把路径条件用 AND 连接，并记录覆盖样本数与叶内多数类比例。"
              "需要强调：叶内比例是训练集频率，不是校准后的概率，不能与贝叶斯后验直接等同。")

    heading(doc, "4.4  交互式诊断工作台", level=2)
    para(doc, "为了让知识表达“看得见”，项目用原生 HTML/CSS/JavaScript 实现了工作台，不依赖后端。"
              "Python 侧 export_model.py 把先验、16 个似然、决策树和 14 条示例病例写入 web/model.js；"
              "浏览器端加载后，用同样的分解公式计算后验，沿同样的树结构预测。每个症状提供"
              "“是 / 否 / 不知道”三态：选“否”会把 (1 − p) 乘进似然，选“不知道”则直接省略该因子。"
              "页面还支持 ?case=序号&hide=E_123,E_201 参数，便于复现缺失证据实验。")
    make_table(
        doc,
        ["model.js 字段", "内容"],
        [
            ["labels / features", "5 类疾病与 16 个证据的代码、中文名、类型"],
            ["prior", "5 个先验 P(Disease)"],
            ["likelihood", "每个证据在 5 类疾病下的 P(证据 = 是 | 疾病)"],
            ["tree / treeSize", "训练好的 ID3 树、节点数 / 叶子数 / 深度"],
            ["cases", "14 条测试病例，点击即可载入特征与年龄性别"],
        ],
        widths=[4.2, 11.6],
        caption_text="表 5  web/model.js 的数据契约",
        body_left=True,
    )
    para(doc, "工作台的状态只有 age、sex 和 ev 字典三部分，任何按钮或下拉框变化都会触发一次完整的重算，"
              "不存在缓存不一致。页面不写死任何准确率或结论数字：同一份 CPT 既供 Python 报告使用，"
              "也供浏览器推理使用，因此截图中的每个百分数都能由仓库代码复现。")
    lead = doc.add_paragraph()
    lead.paragraph_format.keep_with_next = True
    set_run_font(lead.add_run("图 1 是工作台在 test-261 上的实际界面："), BODY_FONT, 10.5)
    figure(doc, "fig-web.png", 15.6,
           "图 1  交互式诊断工作台：同一病例的贝叶斯后验（80.1% 上感）与决策树路径（84.9% 上感）")

    heading(doc, "4.5  可复现性与测试", level=2)
    para(doc, "项目提供 run_all.ps1 一键重跑三份报告并刷新前端模型；HTML 报告为单文件、离线可开，"
              "样式与数据均内嵌或本地引用。单元测试不依赖第三方库，除了形状与归一化检查，"
              "还验证了“改变合法消元顺序后后验不变”这一语义性质，防止因子实现出现隐蔽错误。")

    # ---------------- 5 运行结果 ----------------
    heading(doc, "5  运行结果")

    heading(doc, "5.1  命令行运行", level=2)
    para(doc, "在项目根目录依次执行三条命令，分别生成完整病例、缺失证据和留出集评估报告：")
    code_block(doc, """> python -B python-lab/run.py --case 156 --html reports/report.html
病例 test-156 · 真实标签 上呼吸道感染
贝叶斯后验：上呼吸道感染 100.0%  流感 0.0%  支气管炎 0.0%
决策树：上呼吸道感染，置信度 84.9%，完整路径

> python -B python-lab/run.py --case 156 --hide E_123 --html reports/missing.html
病例 test-156 · 真实标签 上呼吸道感染
贝叶斯后验：上呼吸道感染 100.0%  流感 0.0%  支气管炎 0.0%
决策树：支气管炎，置信度 20.0%，发生回退
""", size=8)
    para(doc, "第三条命令在完整测试集上评估三种模型，并生成带混淆矩阵的报告：")
    code_block(doc, """> python -B python-lab/run.py --evaluate --html reports/evaluation.html
贝叶斯网络: 97.80%    预剪枝决策树: 85.80%    未剪枝决策树: 96.50%
""", size=8)
    para(doc, "终端输出与网页报告使用同一份结果对象，避免“截图数字”和“代码数字”不一致。")

    heading(doc, "5.2  单病例解释报告", level=2)
    para(doc, "图 2 是 test-156 的完整报告。该病例 16 个证据全部观测，贝叶斯网络给出上呼吸道感染 100%，"
              "归一化分母 Z = 0.00107183；决策树沿“COPD 史 = 否 → 乏力 = 否 → 咽痛 = 是 → 寒战 = 否”"
              "到达叶节点，预测上感，叶内置信度 84.9%，覆盖 729 条训练样本。"
              "页面下方列出全部 9 条 IF–THEN 规则，其中“COPD 史 = 是 且 肌肉酸痛 = 否 且 寒战 = 否 且 "
              "食欲下降 = 否 → 支气管炎”覆盖 651 条、置信度 98.2%。")
    figure(doc, "fig-report.png", 15.2,
           "图 2  test-156 的双模型解释报告（贝叶斯后验与决策树判定路径）")

    heading(doc, "5.3  缺失证据：两种“不知道”", level=2)
    para(doc, "保持同一病例，只把 COPD 史（E_123）设为未观测，结果如图 3。"
              "贝叶斯网络仍然给出上感 100%，因为它把 E_123 的两种取值分别代入后求和，"
              "其他 15 个强证据足以支撑结论；决策树却停在根节点：根节点特征未知，无法选择分支，"
              "只能回退到多数类“支气管炎”，置信度仅 20.0%，并明确标记 fallback。"
              "这一对比说明：概率模型可以自然地处理部分观测，而判别树的知识是“按特征取值分治”的，"
              "对关键特征的缺失更脆弱。")
    figure(doc, "fig-missing.png", 15.2,
           "图 3  隐藏 COPD 史后，贝叶斯网络维持结论，决策树在根节点回退")

    heading(doc, "5.4  留出集评估", level=2)
    para(doc, "在 1,000 例从未参与训练的测试集上评估三种模型，结果如图 4 与表 6。"
              "贝叶斯网络准确率 97.80%，未剪枝决策树 96.50%，预剪枝决策树 85.80%。"
              "预剪枝树只有 17 个节点、9 个叶子、深度 4；未剪枝树膨胀到 334 个节点、180 个叶子、深度 18。")
    make_table(
        doc,
        ["模型", "准确率", "节点数", "叶子数", "最大深度"],
        [
            ["贝叶斯网络", "97.80%", "17", "—", "—"],
            ["预剪枝决策树", "85.80%", "17", "9", "4"],
            ["未剪枝决策树", "96.50%", "334", "180", "18"],
        ],
        widths=[5.0, 3.0, 2.6, 2.6, 2.6],
        caption_text="表 6  三种模型的规模与留出集准确率",
    )
    figure(doc, "fig-eval.png", 15.6,
           "图 4  三种模型在留出集上的准确率与混淆矩阵")

    # ---------------- 6 分析 ----------------
    heading(doc, "6  结果分析")

    heading(doc, "6.1  为什么贝叶斯网络明显更好", level=2)
    para(doc, "这份数据的 16 个症状具有很强的判别力，且生成过程接近“疾病 → 症状”的因果方向，"
              "正好匹配星形贝叶斯网络的分解假设。即使条件独立假设并不完全成立，"
              "它在 165 个参数下仍能给出稳定后验。决策树是轴对齐的硬分裂：每次只用一个特征切分，"
              "深度 4 最多 4 层，预剪枝又要求每个分支至少 8 例，导致它欠拟合，"
              "把大量“上感/流感”病例分到同一个叶子。取消预剪枝后，树用 180 个叶子记忆训练集，"
              "准确率升到 96.50%，但模型体积和可读性都大幅下降，且仍略低于贝叶斯网络。")

    heading(doc, "6.2  混淆矩阵说明了什么", level=2)
    para(doc, "贝叶斯网络 1,000 例中错 22 例，错误主要集中在“肺炎 → 支气管炎”（10 例），"
              "以及少量“上感 ↔ 流感”。这两组疾病在症状上有大量重叠，单靠 16 个二元证据难以完全分开。"
              "预剪枝树错 142 例，其中“上感 → 肺炎”34 例、“上感 → 过敏”18 例、“支气管炎 → 上感/过敏”各 23 例，"
              "说明深度限制使它无法利用后续特征细分。未剪枝树错 35 例，错误分布更分散，"
              "但“上感 → 流感”仍有 8 例。整体上，贝叶斯网络在少数类边界上更稳，"
              "树则更容易受叶节点样本数的影响。")

    heading(doc, "6.3  缺失证据的语义差异", level=2)
    para(doc, "工作台中 test-261 是一个更细致的例子：完整证据下，贝叶斯网络给出上感 80.1%、流感 19.9%，"
              "决策树预测上感、置信度 84.9%。只把 COPD 史改为“不知道”后，贝叶斯后验变为 80.0% / 19.8%，"
              "几乎不变；决策树却从 4 层路径直接退化为根节点回退，预测支气管炎、置信度 20.0%。"
              "原因不是谁“更准”，而是两种知识表示对未知的编码不同：概率图把未知变量边缘化，"
              "树把未知当作“无法提问”。在问诊场景中，前者更符合“先给一个带不确定性的判断，再继续问”的需求。")

    heading(doc, "6.4  可解释性的两种形态", level=2)
    para(doc, "贝叶斯网络解释的是“证据如何改变概率”：先验、每个似然、归一化分母和消元中间表都可展开，"
              "适合回答“为什么这个结论的概率是 80%”。决策树解释的是“哪条规则命中了”："
              "路径、叶节点样本分布、覆盖数和置信度一目了然，适合回答“模型依据哪几个条件做了判断”。"
              "但两者都有边界：贝叶斯网络的条件独立假设会放大证据，后验容易饱和到 100%；"
              "树的叶内比例不是校准概率，且规则之间可能重叠。实验中 test-156 的树置信度 84.9% 与"
              "贝叶斯后验 100% 的差异，正是两种“置信”含义不同的体现。")

    heading(doc, "6.5  局限与改进方向", level=2)
    for text in [
        "（1）结构是人工设定的星形网络，未做结构学习；若加入症状之间的依赖，后验会更可信，但推理代价更高。",
        "（2）年龄只用于决策树，贝叶斯网络未使用年龄与性别；可将年龄分箱后作为额外父节点。",
        "（3）数据是类别均衡的合成子集，不能代表真实发病率；真实场景需要用人群先验重新校准。",
        "（4）树只实现了 ID3；可扩展 C4.5 的增益率与连续阈值、CART 的基尼指数与二叉分裂，"
        "并用验证集选择深度与最小叶样本数。",
        "（5）交互工作台目前是单机静态页面，后续可加入“下一个该问哪个症状”的信息增益/互信息推荐。",
    ]:
        para(doc, text)

    # ---------------- 7 问题与解决 ----------------
    heading(doc, "7  遇到的问题与解决")
    para(doc, "（1）位掩码解码与年龄分箱。最初直接按 CSV 列名读取会丢失二元证据的紧凑编码；"
              "改为按 features 顺序逐位解码，并用 (mask >> i) & 1 验证，前 5 条记录与课程示例一致。"
              "年龄是连续值，ID3 无法直接分支，按课程约定分为四段后才进入树。")
    para(doc, "（2）零概率与平滑。某些症状与某类疾病在训练集中从不同时出现，未平滑时联合概率为 0，"
              "整条后验会塌缩。加入 α = 1 的拉普拉斯平滑后，CPT 每行仍严格归一化，单元测试对此做了断言。")
    para(doc, "（3）因子乘法的列对齐。最初假设两张因子的变量顺序一致，遇到“证据已被 restrict 删除”的因子时"
              "会错位。改为按变量名建立下标映射，只合并共享变量取值相同的行，并用“交换消元顺序后后验不变”"
              "的测试兜底。")
    para(doc, "（4）前端数值类型。Python 导出的树以 0/1 为分支键，JSON 序列化后变成字符串 \"0\"/\"1\"；"
              "JavaScript 用数字索引会取不到子节点。统一用 String(value) 查找后，路径与 Python 端完全一致。")
    para(doc, "（5）工程发布。GitHub 的 HTTPS 访问在当前 Windows 环境下因 schannel 凭证问题失败，"
              "切换 Git 的 OpenSSL 后端并复用系统凭据后恢复；报告与截图全部由脚本生成，避免手工改数字。")

    # ---------------- 8 总结与心得 ----------------
    heading(doc, "8  总结与心得")
    para(doc, "这次实验让我最直观地体会到：知识表达不是“把数据塞进模型”，而是决定“知识以什么形式存在”。"
              "贝叶斯网络存的是概率表和依赖结构，因此它能回答带不确定性的问题，也能优雅地处理缺失证据；"
              "决策树存的是判别规则，因此它的人读成本低、解释路径短，但对训练分布和特征缺失更敏感。"
              "同一个病例，两种模型给出相近的结论，却讲出完全不同的理由——这正是本实验最有价值的部分。")
    para(doc, "实现层面，变量消元让我第一次真正理解“条件独立”如何把指数级的联合表拆成可计算的小因子；"
              "信息增益则让我看到“一个问题有多好”可以被量化。把 97.80%、85.80%、96.50% 三个数字"
              "和混淆矩阵放在一起看，比单独记住公式更能说明模型假设与数据分布的匹配程度。")
    para(doc, "关于 AI 的使用：我用 AI 辅助梳理了变量消元的因子运算顺序、检查了前端状态管理的边界情况，"
              "也让它帮助生成报告初稿和排版脚本。但所有结论都回到数据与测试：每个准确率由 run.py 重新计算，"
              "关键性质由 7 项单元测试验证，截图由无头浏览器实际渲染。AI 更像是结对编程的同伴，"
              "能加速理解和实现，但不能替代对假设、数据和结果的判断。")
    para(doc, "后续如果有更多时间，我希望把结构学习（如 hill-climbing 加 BIC 评分）和 C4.5/CART 的对照做完整，"
              "并给工作台加入“主动问诊”推荐：每一步选择信息增益最大的症状提问，"
              "让系统从“解释已有证据”走向“决定下一步收集什么证据”。")

    # ---------------- 9 参考 ----------------
    heading(doc, "9  参考资料")
    refs = [
        "[1] 课程网站. 用 Python 从零实现知识表达实验[EB/OL]. "
        "https://relumeow.top/AIIntroduceCourse/ch4-kr/tutorial.html",
        "[2] 课程网站. 诊断工作台[EB/OL]. https://relumeow.top/AIIntroduceCourse/ch4-kr/playground.html",
        "[3] Tchango A., et al. DDXPlus: A New Dataset for Automated Medical Diagnosis[C]. "
        "NeurIPS 2022 Datasets and Benchmarks Track.",
        "[4] Russell S., Norvig P. Artificial Intelligence: A Modern Approach (4th ed.)[M]. Pearson, 2021.",
        "[5] Quinlan J. R. Induction of Decision Trees[J]. Machine Learning, 1986, 1(1): 81–106.",
        "[6] 本项目 GitHub 仓库. https://github.com/hulong877-eng/ddxplus-knowledge-lab",
    ]
    for ref in refs:
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.0)
        p.paragraph_format.first_line_indent = Cm(0)
        p.paragraph_format.space_after = Pt(3)
        set_run_font(p.add_run(ref), BODY_FONT, 9.5)

    # ---------------- 附录 ----------------
    heading(doc, "附录 A  复现命令")
    code_block(doc, """git clone https://github.com/hulong877-eng/ddxplus-knowledge-lab.git
cd ddxplus-knowledge-lab

python -B python-lab/run.py --case 156 --html reports/report.html
python -B python-lab/run.py --case 156 --hide E_123 --html reports/missing.html
python -B python-lab/run.py --case 156 --evaluate --html reports/evaluation.html
python -B python-lab/export_model.py

# 交互工作台
python -m http.server 8765
# 打开 http://127.0.0.1:8765/web/index.html
""")
    para(doc, "仓库同时提供 run_all.ps1（Windows）与 7 项单元测试；报告中的三张 HTML 截图分别对应 "
              "reports/report.html、missing.html、evaluation.html。")

    out = DOCS / "实验报告.docx"
    doc.save(out)
    print(f"已生成 {out}（{out.stat().st_size / 1024:.0f} KB）")


if __name__ == "__main__":
    build()

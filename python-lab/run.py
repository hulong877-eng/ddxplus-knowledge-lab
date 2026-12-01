"""训练贝叶斯网络与 ID3 决策树，解释一份病例，并生成可视化 HTML 报告。

示例：
    python python-lab/run.py --case 156 --html reports/report.html
    python python-lab/run.py --case 156 --hide E_123 --html reports/missing.html
    python python-lab/run.py --evaluate --html reports/evaluation.html
"""

import argparse
import json
from collections import Counter
from html import escape
from pathlib import Path

from bayes import estimate_network, infer
from data import load_dataset
from tree import build_tree, predict, rules, tree_size

NOTICE = "仅用于教学，不构成医疗建议或临床决策依据。"


def evaluate(rows, labels, classifier):
    """统计混淆矩阵与准确率。分类器只接收 x，真实标签仅用于核对。"""
    pairs = Counter((row["label"], classifier(row["x"])) for row in rows)
    matrix = [[pairs[actual, predicted] for predicted in labels] for actual in labels]
    correct = sum(matrix[i][i] for i in range(len(labels)))
    return {"accuracy": correct / len(rows), "matrix": matrix, "n": len(rows)}


def label_value(value):
    return {1: "是", 0: "否", None: "不知道"}.get(value, str(value))


def render_report(result, features, labels):
    """把一次实验结果渲染成可离线打开的单页 HTML。"""

    def feature_name(key):
        return escape(features.get(key, key))

    def rule_text(rule):
        conditions = " 且 ".join(
            feature_name(key) + " = " + escape(label_value(value))
            for key, value in rule["conditions"]
        )
        return f'IF {conditions or "TRUE"} THEN {escape(labels[rule["label"]])}'

    def matrix_table(matrix):
        short = {"urti": "上感", "bron": "支气管炎", "pneu": "肺炎",
                 "flu": "流感", "sinu": "过敏"}
        head = "".join(f"<th>{short.get(key, name)}</th>" for key, name in labels.items())
        body = ""
        for key, row in zip(labels, matrix):
            cells = ""
            for value in row:
                # 只按本行最大值为底色，避免数量级不同的行难以比较。
                shade = value / max(row) if max(row) else 0
                cells += f'<td style="background:rgba(79,70,229,{shade * .18:.3f})">{value}</td>'
            body += f"<tr><th>{short.get(key, labels[key])}</th>{cells}</tr>"
        return (
            f'<table class="matrix"><thead><tr><th>真实 \\ 预测</th>{head}</tr></thead>'
            f"<tbody>{body}</tbody></table>"
        )

    # 贝叶斯后验条：用 div 宽度而不是 <meter>，截图和打印都稳定。
    bars = "".join(
        f'<div class="bar-row"><span class="bar-name">{escape(labels[key])}</span>'
        f'<span class="bar-track"><span class="bar-fill" style="width:{probability:.2%}"></span></span>'
        f'<span class="bar-value">{probability:.1%}</span></div>'
        for key, probability in result["posterior"]
    )

    prediction = result["prediction"]
    path = "".join(
        f'<li><b>{feature_name(step["feature"])}</b> = {escape(label_value(step["value"]))}'
        + ('<em class="fallback">缺失 / 未见取值，回退到当前节点的多数类</em>'
           if step["fallback"] else "") + "</li>"
        for step in prediction["path"]
    ) or "<li>根节点直接给出分类，没有分支条件。</li>"

    distribution = "".join(
        f'<span class="chip">{escape(labels[key])} <b>{count}</b></span>'
        for key, count in sorted(prediction["counts"].items(), key=lambda kv: -kv[1])
    )
    rule_rows = "".join(
        f"<tr><td>{rule_text(rule)}</td><td>{escape(labels[rule['label']])}</td>"
        f"<td>{rule['n']}</td><td>{rule['confidence']:.1%}</td></tr>"
        for rule in result["rules"]
    )
    evidence = "".join(
        f'<span class="chip ev"><b>{feature_name(key)}</b> = {escape(label_value(value))}</span>'
        for key, value in result["evidence"].items()
    )
    trace = escape(json.dumps(result["elimination"], ensure_ascii=False, indent=2))
    trace_block = (
        f'<details><summary>展开变量消元过程（{len(result["elimination"])} 个隐藏变量）</summary><pre>{trace}</pre></details>'
        if result["elimination"] else
        '<p class="muted">本例 16 个证据全部已观测，没有隐藏变量需要消元；后验由先验乘各似然后归一化直接得到。</p>'
    )

    evaluations = ""
    if "evaluation" in result:
        cards = ""
        for name, metrics in result["evaluation"].items():
            size = metrics.get("size")
            detail = (
                f'<p class="muted">{size["nodes"]} 个节点 · {size["leaves"]} 个叶子 · '
                f'最大深度 {size["depth"]}</p>' if size else
                '<p class="muted">17 个节点：1 个疾病节点 + 16 个证据节点</p>'
            )
            cards += (
                f'<section class="eval-card"><h3>{escape(name)}</h3>'
                f'<p class="big">{metrics["accuracy"]:.2%}</p>{detail}'
                f'{matrix_table(metrics["matrix"])}</section>'
            )
        evaluations = (
            '<h2>留出集评估 <span class="muted">· 1,000 例从未参与训练</span></h2>'
            '<p class="muted">矩阵中：上感 = 上呼吸道感染，过敏 = 过敏性鼻窦炎。</p>'
            f'<div class="eval-grid">{cards}</div>'
        )

    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>知识表达实验报告 · {escape(result["case"])}</title>
<style>
  :root {{ --ink:#16213a; --muted:#64708a; --line:#e2e7f2; --brand:#4f46e5; --teal:#0f9d8f; }}
  * {{ box-sizing:border-box; }}
  body {{ margin:0; background:#f3f5fb; color:var(--ink);
         font:15px/1.7 "Segoe UI","Microsoft YaHei",system-ui,sans-serif; }}
  .page {{ max-width:1080px; margin:0 auto; padding:36px 24px 64px; }}
  header.hero {{ background:linear-gradient(135deg,#312e81,#4f46e5 55%,#0f9d8f);
    color:#fff; border-radius:20px; padding:30px 34px; box-shadow:0 18px 40px rgba(49,46,129,.25); }}
  header.hero .eyebrow {{ font-size:12px; letter-spacing:.18em; opacity:.8; text-transform:uppercase; }}
  header.hero h1 {{ margin:8px 0 6px; font-size:30px; }}
  header.hero p {{ margin:0; opacity:.9; }}
  .hero-meta {{ display:flex; gap:10px; flex-wrap:wrap; margin-top:18px; }}
  .hero-meta span {{ background:rgba(255,255,255,.16); border:1px solid rgba(255,255,255,.25);
    padding:4px 12px; border-radius:999px; font-size:13px; }}
  h2 {{ font-size:20px; margin:34px 0 14px; }}
  .card {{ background:#fff; border:1px solid var(--line); border-radius:16px;
    padding:22px 24px; margin:14px 0; box-shadow:0 6px 18px rgba(22,33,58,.05); }}
  .grid2 {{ display:grid; grid-template-columns:1fr 1fr; gap:14px; }}
  @media (max-width:820px) {{ .grid2 {{ grid-template-columns:1fr; }} }}
  .bar-row {{ display:grid; grid-template-columns:120px 1fr 64px; align-items:center;
    gap:12px; margin:9px 0; }}
  .bar-track {{ height:16px; background:#eef1f8; border-radius:999px; overflow:hidden; }}
  .bar-fill {{ display:block; height:100%; border-radius:999px;
    background:linear-gradient(90deg,#6366f1,#0f9d8f); }}
  .bar-value {{ text-align:right; font-variant-numeric:tabular-nums; font-weight:600; }}
  .muted {{ color:var(--muted); font-size:13px; }}
  .chip {{ display:inline-block; background:#f0f3fa; border:1px solid var(--line);
    border-radius:999px; padding:3px 11px; margin:3px 4px 3px 0; font-size:13px; }}
  .chip.ev {{ background:#eef2ff; }}
  ol.path {{ margin:6px 0 0; padding-left:22px; }}
  ol.path li {{ margin:7px 0; }}
  .fallback {{ display:block; color:#b45309; font-size:12px; font-style:normal; }}
  .verdict {{ display:flex; align-items:baseline; gap:12px; flex-wrap:wrap;
    background:#f0fdfa; border:1px solid #99f6e4; border-radius:12px; padding:12px 16px; }}
  .verdict b {{ font-size:22px; color:#0f766e; }}
  details {{ margin-top:14px; }}
  summary {{ cursor:pointer; color:var(--brand); font-weight:600; }}
  pre {{ background:#101728; color:#dbe4ff; padding:16px; border-radius:12px;
    overflow:auto; max-height:360px; font-size:12px; line-height:1.55; }}
  table {{ width:100%; border-collapse:collapse; font-size:13px; }}
  th, td {{ border-bottom:1px solid var(--line); padding:7px 9px; text-align:left; }}
  table.matrix th, table.matrix td {{ text-align:center; padding:8px 6px; }}
  table.matrix tbody th {{ text-align:left; white-space:nowrap; }}
  .eval-grid {{ display:grid; grid-template-columns:repeat(3,1fr); gap:14px; }}
  @media (max-width:900px) {{ .eval-grid {{ grid-template-columns:1fr; }} }}
  .eval-card {{ background:#fff; border:1px solid var(--line); border-radius:16px; padding:18px; }}
  .eval-card h3 {{ margin:0; font-size:15px; }}
  .eval-card .big {{ font-size:34px; font-weight:700; margin:4px 0; color:var(--brand); }}
  footer {{ margin-top:30px; color:var(--muted); font-size:12px; text-align:center; }}
</style></head>
<body><div class="page">
<header class="hero">
  <div class="eyebrow">Knowledge Representation · DDXPlus</div>
  <h1>病例 {escape(result["case"])} 的双模型诊断解释</h1>
  <p>贝叶斯网络给概率，ID3 决策树给路径。所有数字都来自本次运行。</p>
  <div class="hero-meta">
    <span>训练 4,000 例</span><span>测试 1,000 例</span>
    <span>5 种呼吸道疾病</span><span>16 个二元证据 + 年龄 + 性别</span>
    <span>真实标签：{escape(labels[result["gold"]])}</span>
  </div>
</header>

<h2>输入证据</h2>
<div class="card">{evidence or '<span class="muted">没有输入任何证据，此时输出即先验。</span>'}
  <p class="muted">“是”表示已观测存在，“否”表示已观测不存在；未列出的特征视为“不知道”，推理时求和消去。</p>
</div>

<div class="grid2">
  <div class="card">
    <h2 style="margin-top:0">贝叶斯网络后验</h2>
    {bars}
    <p class="muted">归一化分母 Z = P(证据) = {result["normalizer"]:.6g}。排序第一即网络预测。</p>
    {trace_block}
  </div>
  <div class="card">
    <h2 style="margin-top:0">决策树判定路径</h2>
    <div class="verdict"><span>预测</span><b>{escape(labels[prediction["label"]])}</b>
      <span class="muted">叶节点置信度 {prediction["confidence"]:.1%} · 覆盖 {prediction["n"]} 条训练样本</span></div>
    <ol class="path">{path}</ol>
    <p class="muted" style="margin-bottom:2px">叶节点类别分布</p>
    <div>{distribution}</div>
    <p class="muted">树规模：{result["tree_size"]["nodes"]} 个节点 / {result["tree_size"]["leaves"]} 个叶子 / 深度 {result["tree_size"]["depth"]}。</p>
  </div>
</div>

<h2>全部 IF–THEN 规则</h2>
<div class="card">
<table><thead><tr><th>规则</th><th>结论</th><th>覆盖</th><th>置信度</th></tr></thead>
<tbody>{rule_rows}</tbody></table></div>

{evaluations}

<footer>{NOTICE}<br>数据来源：DDXPlus（Tchango et al., NeurIPS 2022 Datasets &amp; Benchmarks）。</footer>
</div></body></html>"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--case", type=int, default=156, help="测试集行号，0–999")
    parser.add_argument("--depth", type=int, default=4, help="决策树最大深度")
    parser.add_argument("--min-leaf", type=int, default=8, help="最小叶样本数")
    parser.add_argument("--hide", nargs="+", default=[], metavar="FEATURE",
                        help="把指定特征设为未观测，例如 E_123")
    parser.add_argument("--evaluate", action="store_true", help="在 1,000 例测试集上评估")
    parser.add_argument("--html", type=Path, help="输出 HTML 报告的路径")
    parser.add_argument("--json", type=Path, help="同时输出原始结果 JSON")
    args = parser.parse_args()

    train, test, binary_features, labels = load_dataset()
    all_features = dict(binary_features, age="年龄段", sex="性别")

    if not 0 <= args.case < len(test):
        parser.error(f"--case 必须在 0–{len(test) - 1} 之间")
    unknown = set(args.hide) - all_features.keys()
    if unknown:
        parser.error("未知特征：" + "、".join(sorted(unknown)))
    if args.depth < 0 or args.min_leaf < 1:
        parser.error("--depth 至少为 0，--min-leaf 至少为 1")

    # 只用训练集估计参数和建树；测试集只在最后评估时使用。
    network = estimate_network(train, binary_features, labels)
    tree = build_tree(train, all_features, args.depth, args.min_leaf)
    case = test[args.case]
    evidence = {k: v for k, v in case["x"].items() if k not in args.hide}

    def bayes_predict(x):
        binary = {k: x[k] for k in binary_features if k in x}
        return infer(network, "Disease", binary)

    posterior, normalizer, trace = bayes_predict(evidence)
    result = {
        "notice": NOTICE,
        "case": case["id"],
        "gold": case["label"],
        "evidence": evidence,
        "posterior": posterior,
        "normalizer": normalizer,
        "elimination": trace,
        "prediction": predict(tree, evidence),
        "tree_size": tree_size(tree),
        "rules": rules(tree),
    }

    if args.evaluate:
        baseline = build_tree(train, all_features, max_depth=None, min_leaf=1)
        result["evaluation"] = {
            "贝叶斯网络": evaluate(test, labels, lambda x: bayes_predict(x)[0][0][0]),
            "预剪枝决策树": dict(
                evaluate(test, labels, lambda x: predict(tree, x)["label"]),
                size=tree_size(tree),
            ),
            "未剪枝决策树": dict(
                evaluate(test, labels, lambda x: predict(baseline, x)["label"]),
                size=tree_size(baseline),
            ),
        }

    if args.html:
        args.html.parent.mkdir(parents=True, exist_ok=True)
        args.html.write_text(render_report(result, all_features, labels), encoding="utf-8")
        print(f"HTML 报告已写入 {args.html}")
    if args.json:
        args.json.parent.mkdir(parents=True, exist_ok=True)
        args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"JSON 结果已写入 {args.json}")

    # 终端摘要：方便在不打开浏览器时快速核对。
    print(f"\n病例 {case['id']} · 真实标签 {labels[case['label']]}")
    print("贝叶斯后验：" + "  ".join(f"{labels[k]} {p:.1%}" for k, p in posterior[:3]))
    print(f"决策树：{labels[result['prediction']['label']]}，"
          f"置信度 {result['prediction']['confidence']:.1%}，"
          f"{'发生回退' if result['prediction']['fallback'] else '完整路径'}")
    if "evaluation" in result:
        print("\n测试集准确率：")
        for name, metrics in result["evaluation"].items():
            print(f"  {name}: {metrics['accuracy']:.2%}")


if __name__ == "__main__":
    main()

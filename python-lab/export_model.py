"""把训练好的贝叶斯网络与决策树导出给浏览器工作台使用。

生成 web/model.js，内容是一个 window.MODEL 对象，包含：
  - 疾病与特征的中文名
  - 先验 P(Disease) 与每个特征的似然 P(E=1 | Disease)
  - 训练好的 ID3 决策树
  - 若干条测试病例，供交互页面一键加载
  - 本次实验的留出集指标，供页面展示
"""

import json
from pathlib import Path

from bayes import estimate_network, infer
from data import load_dataset
from tree import build_tree, predict, tree_size

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "web" / "model.js"


def pick_cases(train, test, network, tree, features, labels):
    """每种疾病挑 2 条“模型有把握且判断正确”的测试病例，另加 1 条易混淆病例。"""
    picked, seen = [], {key: 0 for key in labels}
    for row in test:
        golden = row["label"]
        if seen[golden] >= 2:
            continue
        binary = {k: row["x"][k] for k in features}
        posterior, _, _ = infer(network, "Disease", binary)
        if posterior[0][0] == golden and posterior[0][1] > 0.92:
            picked.append(row)
            seen[golden] += 1
        if all(count >= 2 for count in seen.values()):
            break
    return picked


def main():
    train, test, features, labels = load_dataset()
    network = estimate_network(train, features, labels)
    tree = build_tree(train, [*features, "age", "sex"], max_depth=4, min_leaf=8)

    prior = {label: network["Disease"]["cpt"][(label,)] for label in labels}
    likelihood = {
        feature: {
            label: network[feature]["cpt"][(label, 1)]
            for label in labels
        }
        for feature in features
    }

    cases = pick_cases(train, test, network, tree, features, labels)
    # 补充几条“不那么确定”的病例：后验有层次，决策树路径更长，更适合演示。
    curated = [261, 40, 25, 18]
    curated_ids = {test[i]["id"] for i in curated}
    cases = [test[i] for i in curated] + [row for row in cases if row["id"] not in curated_ids]
    payload = {
        "meta": {
            "name": "DDXPlus 呼吸道子集",
            "trainRows": len(train),
            "testRows": len(test),
            "notice": "仅用于教学，不构成医疗建议或临床决策依据。",
        },
        "labels": [{"k": key, "n": name} for key, name in labels.items()],
        "features": [
            {"k": key, "n": name, "type": "risk" if key in
             ("E_79", "E_123", "E_222", "E_41") else "symptom"}
            for key, name in features.items()
        ],
        "prior": prior,
        "likelihood": likelihood,
        "tree": tree,
        "treeSize": tree_size(tree),
        "cases": [
            {"id": row["id"], "x": row["x"], "label": row["label"]}
            for row in cases
        ],
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    text = "/* 由 python-lab/export_model.py 自动生成，请勿手工修改。 */\n"
    text += "window.MODEL = " + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + ";\n"
    OUT.write_text(text, encoding="utf-8")
    print(f"已写入 {OUT}（{OUT.stat().st_size / 1024:.0f} KB，{len(payload['cases'])} 条示例病例）")


if __name__ == "__main__":
    main()

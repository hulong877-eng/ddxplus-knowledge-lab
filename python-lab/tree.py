"""ID3 决策树：用信息增益选择分裂特征，支持深度限制与最小叶样本数预剪枝。

树节点是普通字典，方便直接序列化成 JSON：
  内部节点：{"label", "counts", "n", "feature", "gain", "children"}
  叶  节点：{"label", "counts", "n"}
其中 label 是当前节点的多数类，counts 是训练样本的类别分布，n 是样本数。
"""

from collections import Counter, defaultdict
from math import log2


def entropy(rows):
    """标签的信息熵 H = -Σ p log2 p。节点纯净时为 0。"""
    counts = Counter(row["label"] for row in rows)
    proportions = (count / len(rows) for count in counts.values())
    return -sum(p * log2(p) for p in proportions)


def score_split(rows, feature):
    """返回 (信息增益, {特征取值: 子集})。"""
    groups = defaultdict(list)
    for row in rows:
        groups[row["x"][feature]].append(row)
    remaining = sum(
        len(group) / len(rows) * entropy(group) for group in groups.values()
    )
    return entropy(rows) - remaining, dict(groups)


def build_tree(rows, features, max_depth=4, min_leaf=8):
    """递归建树。根节点深度为 0，max_depth=None 表示不限制深度。"""
    if not rows or min_leaf < 1 or (max_depth is not None and max_depth < 0):
        raise ValueError("检查训练集、深度和最小叶样本数")

    def grow(subset, available, depth):
        counts = Counter(row["label"] for row in subset)
        label = min(counts, key=lambda key: (-counts[key], key))
        node = {"label": label, "counts": dict(counts), "n": len(subset)}

        if len(counts) == 1 or (max_depth is not None and depth >= max_depth):
            return node

        best_gain = 1e-9
        best = None
        for feature in available:
            gain, groups = score_split(subset, feature)
            # 预剪枝：必须有至少两个分支，且每个分支都不少于 min_leaf 条。
            if (len(groups) > 1
                    and min(map(len, groups.values())) >= min_leaf
                    and gain > best_gain):
                best_gain = gain
                best = feature, groups

        if best is None:
            return node

        feature, groups = best
        remaining = [key for key in available if key != feature]
        node.update(
            feature=feature,
            gain=best_gain,
            children={
                value: grow(group, remaining, depth + 1)
                for value, group in groups.items()
            },
        )
        return node

    return grow(rows, list(features), 0)


def predict(node, evidence):
    """沿树预测。遇到缺失特征或未见取值时停在当前节点，返回该节点多数类。"""
    path = []
    while "children" in node:
        feature = node["feature"]
        value = evidence.get(feature)
        child = node["children"].get(value)
        path.append({"feature": feature, "value": value, "fallback": child is None})
        if child is None:
            break
        node = child
    return {
        "label": node["label"],
        "path": path,
        "counts": node["counts"],
        "n": node["n"],
        "confidence": node["counts"][node["label"]] / node["n"],
        "fallback": bool(path and path[-1]["fallback"]),
    }


def rules(node, conditions=()):
    """遍历全部叶子，导出 IF-THEN 规则及覆盖样本数、叶内置信度。"""
    if "children" not in node:
        return [{
            "conditions": conditions,
            "label": node["label"],
            "n": node["n"],
            "confidence": node["counts"][node["label"]] / node["n"],
        }]
    return [
        rule
        for value, child in node["children"].items()
        for rule in rules(child, conditions + ((node["feature"], value),))
    ]


def tree_size(node):
    """返回节点数、叶子数、最大深度。"""
    if "children" not in node:
        return {"nodes": 1, "leaves": 1, "depth": 0}
    children = [tree_size(child) for child in node["children"].values()]
    return {
        "nodes": 1 + sum(child["nodes"] for child in children),
        "leaves": sum(child["leaves"] for child in children),
        "depth": 1 + max(child["depth"] for child in children),
    }

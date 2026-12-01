"""贝叶斯网络：用训练计数估计 CPT，用变量消元做精确后验推理。

网络结构（教学简化，星形朴素贝叶斯）：

        Disease
       /   |   \\
    E_181 ... E_41

Disease 是五值根节点，16 个二元证据节点都以 Disease 为唯一父节点。
给定疾病后证据条件独立，因此联合分布可以分解为

    P(D, e1, ..., e16) = P(D) * prod_i P(ei | D)

所有 CPT 都带拉普拉斯平滑，避免训练集中从未出现的组合把概率打成 0。
"""

from collections import Counter, defaultdict
from functools import reduce


def estimate_network(rows, features, labels, alpha=1.0):
    """只用训练集估计先验 P(Disease) 和似然 P(evidence | Disease)。"""
    if not rows or not alpha > 0:
        raise ValueError("需要非空训练集和正的平滑系数")

    totals = Counter(row["label"] for row in rows)
    positive = Counter(
        (row["label"], feature)
        for row in rows
        for feature in features
        if row["x"][feature] == 1
    )

    prior = {
        (label,): (totals[label] + alpha) / (len(rows) + alpha * len(labels))
        for label in labels
    }
    network = {"Disease": {"parents": (), "domain": tuple(labels), "cpt": prior}}

    for feature in features:
        cpt = {}
        for label in labels:
            # 二值特征的拉普拉斯平滑：P(是|d) = (阳性数 + α) / (该类数 + 2α)
            p = (positive[label, feature] + alpha) / (totals[label] + 2 * alpha)
            cpt[label, 0] = 1 - p
            cpt[label, 1] = p
        network[feature] = {
            "parents": ("Disease",),
            "domain": (0, 1),
            "cpt": cpt,
        }
    return network


# ---------------------------------------------------------------------------
# 因子运算：因子用 (scope, table) 表示。
# scope 是变量名元组，table 是以同顺序取值为键、以概率为值的字典。
# ---------------------------------------------------------------------------

def restrict(scope, table, evidence):
    """把证据变量固定为观测值，并从因子中移除这些列。"""
    fixed = [(i, evidence[key]) for i, key in enumerate(scope) if key in evidence]
    remaining = [i for i, key in enumerate(scope) if key not in evidence]
    return tuple(scope[i] for i in remaining), {
        tuple(values[i] for i in remaining): p
        for values, p in table.items()
        if all(values[i] == value for i, value in fixed)
    }


def multiply(left, right):
    """因子相乘：只连接共享变量取值相同的行，权重相乘。"""
    scope_a, table_a = left
    scope_b, table_b = right
    common = [(i, scope_b.index(key)) for i, key in enumerate(scope_a) if key in scope_b]
    extra = [i for i, key in enumerate(scope_b) if key not in scope_a]
    scope = scope_a + tuple(scope_b[i] for i in extra)
    table = {}
    for a, pa in table_a.items():
        for b, pb in table_b.items():
            if all(a[i] == b[j] for i, j in common):
                table[a + tuple(b[i] for i in extra)] = pa * pb
    return scope, table


def sum_out(factor, variable):
    """边缘化：对变量求和，把去掉该变量后相同的行合并。"""
    scope, table = factor
    index = scope.index(variable)
    result = defaultdict(float)
    for values, p in table.items():
        result[values[:index] + values[index + 1:]] += p
    return scope[:index] + scope[index + 1:], dict(result)


def infer(network, query, evidence, order=None):
    """变量消元求 P(query | evidence)。

    返回 (posterior, normalizer, trace)：
      posterior  —— [(取值, 概率), ...]，按概率降序
      normalizer —— P(evidence)，即归一化分母
      trace      —— 每一步消元的输入因子、中间表规模和结果，供报告展示
    """
    if query not in network or query in evidence:
        raise ValueError("查询变量必须存在且未被观测")
    for key, value in evidence.items():
        if key not in network or value not in network[key]["domain"]:
            raise ValueError(f"非法证据：{key}={value}")

    hidden = [key for key in network if key != query and key not in evidence]
    order = hidden if order is None else list(order)
    if len(order) != len(hidden) or set(order) != set(hidden):
        raise ValueError("消元顺序须恰好包含全部隐藏变量")

    # 每个 CPT 先代入证据，得到只含未观测变量的因子。
    factors = [
        restrict(node["parents"] + (key,), node["cpt"], evidence)
        for key, node in network.items()
    ]

    trace = []
    for variable in order:
        # 只合并包含当前变量的因子，避免提前展开整张联合分布。
        bucket = [factor for factor in factors if variable in factor[0]]
        product = reduce(multiply, bucket)
        scope, table = sum_out(product, variable)
        trace.append({
            "variable": variable,
            "input_scopes": [factor[0] for factor in bucket],
            "product_rows": len(product[1]),
            "result_scope": scope,
            "result": [{"values": values, "weight": p} for values, p in table.items()],
        })
        factors = [factor for factor in factors if variable not in factor[0]]
        factors.append((scope, table))

    _, final = reduce(multiply, factors)
    normalizer = sum(final.values())
    if normalizer <= 0:
        raise ValueError("证据联合概率为零，后验无定义")
    posterior = [
        (value, final.get((value,), 0.0) / normalizer)
        for value in network[query]["domain"]
    ]
    return sorted(posterior, key=lambda item: -item[1]), normalizer, trace


def top_label(posterior):
    """取后验概率最高的类别代码。"""
    return posterior[0][0]

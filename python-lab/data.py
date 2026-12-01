"""读取课程提供的 DDXPlus 呼吸道子集，把一条原始记录拆成特征 x 与标签 label。

数据文件 data/ddxplus.js 的内容是：

    window.DDXPLUS = {"meta": ..., "features": [...], "diseases": [...],
                      "train": [[age, sex, disease_index, mask], ...], ...}

这里只做 JSON 解析，不执行任何脚本，因此可以安全地读取课程文件。
"""

import json
from pathlib import Path

DATA_PATH = Path(__file__).resolve().parents[1] / "data" / "ddxplus.js"


def age_group(age):
    """把连续年龄离散化。ID3 需要离散取值才能开分支。"""
    if age < 18:
        return "未成年"
    if age < 40:
        return "18–39"
    if age < 65:
        return "40–64"
    return "65+"


def load_dataset(path=DATA_PATH):
    """返回 (train, test, features, labels)。

    features 是 {E_xxx: 中文名} 的有序字典，labels 是 {疾病代码: 中文名}。
    每条记录形如 {"id": "test-156", "x": {...}, "label": "urti"}。
    """
    source = Path(path).read_text(encoding="utf-8")
    _, found, payload = source.partition("window.DDXPLUS =")
    if not found:
        raise ValueError(f"未在 {path} 中找到 window.DDXPLUS = ... 结构")
    raw = json.loads(payload.strip().removesuffix(";"))

    features = {item["k"]: item["n"] for item in raw["features"]}
    labels = {item["k"]: item["n"] for item in raw["diseases"]}
    label_keys = list(labels)

    def decode(split):
        rows = []
        for index, (age, sex, label_index, mask) in enumerate(raw[split]):
            # 位掩码：第 bit 位为 1 表示第 bit 个证据存在。
            x = {key: (mask >> bit) & 1 for bit, key in enumerate(features)}
            x["age"] = age_group(age)
            x["sex"] = "男" if sex else "女"
            rows.append({
                "id": f"{split}-{index}",
                "x": x,
                "label": label_keys[label_index],
            })
        return rows

    return decode("train"), decode("test"), features, labels


if __name__ == "__main__":
    train, test, features, labels = load_dataset()
    print(f"训练集 {len(train)} 条，测试集 {len(test)} 条，"
          f"{len(features)} 个二元证据，{len(labels)} 种疾病")
    for row in train[:3]:
        print(row["id"], row["x"], row["label"])

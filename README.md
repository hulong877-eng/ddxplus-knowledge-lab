# DDXPlus 疾病诊断工作台

[![tests](https://github.com/hulong877-eng/ddxplus-knowledge-lab/actions/workflows/test.yml/badge.svg)](https://github.com/hulong877-eng/ddxplus-knowledge-lab/actions/workflows/test.yml)

用**贝叶斯网络**与 **ID3 决策树**两种知识表示，对 DDXPlus 呼吸道病例做五分类诊断，并解释每一个判断是怎么来的。

- 贝叶斯网络：星形结构 + 拉普拉斯平滑估计 CPT + **变量消元**精确后验
- 决策树：**信息增益**选择分裂 + 深度 / 最小叶样本数预剪枝 + IF–THEN 规则导出
- 交互工作台：纯前端、离线可用，切换症状即时更新后验与判定路径
- 全部算法只用 Python 标准库实现，无第三方依赖

> 仅用于课程教学，不构成医疗建议或临床决策依据。

## 快速开始

要求 Python 3.9+。

```bash
# 1. 解释一份测试病例（test-156）
python python-lab/run.py --case 156 --html reports/report.html

# 2. 隐藏 COPD 史（E_123），观察两种模型如何处理“不知道”
python python-lab/run.py --case 156 --hide E_123 --html reports/missing.html

# 3. 在 1,000 例留出集上评估三种模型
python python-lab/run.py --evaluate --html reports/evaluation.html
```

打开 `reports/*.html` 即可看到可离线阅读的可视化报告。终端会同时打印后验、树预测和准确率。

交互工作台：

```bash
python -m http.server 8765
# 浏览器打开 http://127.0.0.1:8765/web/index.html
```

工作台默认载入 test-261（贝叶斯 80.1% 上感、决策树 84.9% 上感）。点击症状的“是 / 否 / 不知道”会实时重算；也可用 `?case=0&hide=E_123` 复现“缺失证据”实验。

## 项目结构

```
ddxplus-knowledge-lab/
├── data/ddxplus.js              # 课程提供的 4,000 训练 + 1,000 测试病例
├── python-lab/
│   ├── data.py                  # 解析位掩码、年龄分箱
│   ├── bayes.py                 # CPT 估计 + 因子运算 + 变量消元
│   ├── tree.py                  # 熵、信息增益、ID3 建树、预测、规则
│   ├── run.py                   # 命令行入口 + HTML 报告渲染 + 评估
│   └── export_model.py          # 导出 web/model.js 供浏览器推理
├── web/                         # 交互式诊断工作台（纯前端）
│   ├── index.html
│   ├── style.css
│   ├── app.js
│   └── model.js                 # 自动生成，勿手改
├── reports/                     # 生成的 HTML 报告
├── screenshots/                 # 实验报告使用的运行截图
├── tests/test_lab.py            # 关键性质与指标回归测试
└── docs/                        # 实验报告
```

## 模型

### 贝叶斯网络

```
        Disease (5)
       /   |   ...  \
   E_181  E_97 ... E_41   (16 个二元证据)
```

给定疾病后证据条件独立：

```
P(D, e1..e16) = P(D) · ∏ P(ei | D)
```

每个 CPT 使用拉普拉斯平滑（α = 1），避免零频率。推理时先把证据代入因子，再对隐藏变量逐个 `sum_out`，最后归一化。未观测的特征不会“当成 0”，而是参与求和——这正是“不知道”和“否”的区别。

### 决策树

- 分裂准则：信息增益 `H(parent) − Σ (|child|/|parent|) · H(child)`
- 预剪枝：最大深度 4，最小叶样本数 8
- 缺失值：停在当前节点，返回该节点多数类，并在路径中标记 `fallback`
- 规则：每个叶子导出 `IF ... THEN ...`、覆盖样本数与叶内置信度

超参数来自课程实验设定；`--depth` / `--min-leaf` 可改，便于对照过拟合与欠拟合。

## 实验结果

1,000 例留出集（与训练集不重叠）：

| 模型 | 准确率 | 规模 |
|---|---|---|
| 贝叶斯网络 | **97.80%** | 17 节点 |
| 预剪枝决策树（depth=4, min_leaf=8） | 85.80% | 17 节点 / 9 叶 / 深度 4 |
| 未剪枝决策树 | 96.50% | 334 节点 / 180 叶 / 深度 18 |

预剪枝树规模小、可读性好，但准确率明显低于贝叶斯网络；这说明在这个“强症状、弱交互”的数据集上，条件独立假设带来的偏差小于小树欠拟合的损失。

## 交互工作台

![交互工作台](screenshots/01-web-demo.png)

## 数据

`data/ddxplus.js` 来自课程项目，是 DDXPlus（Tchango et al., NeurIPS 2022 Datasets & Benchmarks）呼吸道子集：5 种疾病、16 个二元证据、年龄、性别，类别等量抽样。每条记录为 `[年龄, 性别, 疾病索引, 位掩码]`。

## 测试

```bash
python -B -m unittest discover -s tests -v
```

## 实验报告

见 [`docs/实验报告.docx`](docs/实验报告.docx) 与 [`docs/实验报告.pdf`](docs/实验报告.pdf)（含 GitHub 链接、运行截图、结果分析与心得）。

## License

MIT

/* DDXPlus 交互工作台：纯前端推理，不上传任何数据。 */
(() => {
  const M = window.MODEL;
  const labelName = Object.fromEntries(M.labels.map(l => [l.k, l.n]));
  const featName = Object.fromEntries(M.features.map(f => [f.k, f.n]));
  const palette = ["#4f46e5", "#7c3aed", "#0f9d8f", "#f59e0b", "#e11d48"];
  const short = { urti: "上感", bron: "支气管炎", pneu: "肺炎", flu: "流感", sinu: "过敏性鼻窦炎" };

  const state = { age: "40–64", sex: "男", ev: {} };
  const $ = id => document.getElementById(id);
  const valText = v => (v === 1 ? "是" : v === 0 ? "否" : "不知道");
  const showVal = v => (v === 0 || v === 1 ? valText(v) : (v ?? "不知道"));

  /* ---------------- 输入区 ---------------- */
  function renderEvidence() {
    const groups = [
      ["症状与体征", M.features.filter(f => f.type === "symptom")],
      ["风险因素", M.features.filter(f => f.type === "risk")],
    ];
    $("evidenceList").innerHTML = groups.map(([title, items]) => `
      <div class="group-title">${title}</div>
      ${items.map(f => `
        <div class="ev-row">
          <div class="ev-name">${f.n}<span>${f.k}</span></div>
          <div class="tri" data-k="${f.k}">
            <button data-v="1">是</button><button data-v="0">否</button><button data-v="u">不知道</button>
          </div>
        </div>`).join("")}
    `).join("");

    $("evidenceList").querySelectorAll(".tri button").forEach(btn => {
      btn.addEventListener("click", () => {
        const key = btn.parentElement.dataset.k;
        const v = btn.dataset.v;
        if (v === "u") delete state.ev[key];
        else state.ev[key] = Number(v);
        syncTri();
        render();
      });
    });
    syncTri();
  }

  function syncTri() {
    $("evidenceList").querySelectorAll(".tri").forEach(tri => {
      const key = tri.dataset.k;
      const v = state.ev[key];
      tri.querySelectorAll("button").forEach(btn => {
        btn.classList.toggle("on", btn.dataset.v === (v === undefined ? "u" : String(v)));
      });
    });
  }

  /* ---------------- 贝叶斯推理 ---------------- */
  function inferBN() {
    const rows = M.labels.map((l, i) => {
      let w = M.prior[l.k];
      for (const f of M.features) {
        const v = state.ev[f.k];
        if (v === 1) w *= M.likelihood[f.k][l.k];
        else if (v === 0) w *= 1 - M.likelihood[f.k][l.k];
      }
      return { k: l.k, n: l.n, w: Math.max(w, 0), color: palette[i] };
    });
    const z = rows.reduce((s, r) => s + r.w, 0) || 1;
    rows.forEach(r => { r.p = r.w / z; });
    rows.sort((a, b) => b.p - a.p);
    return { rows, z };
  }

  /* ---------------- ID3 决策树 ---------------- */
  function predictTree() {
    let node = M.tree;
    const path = [];
    while (node.children) {
      const feature = node.feature;
      const v = feature === "age" ? state.age : feature === "sex" ? state.sex : state.ev[feature];
      const child = v === undefined ? null : node.children[String(v)];
      path.push({ feature, value: v, fallback: !child });
      if (!child) break;
      node = child;
    }
    const counts = Object.entries(node.counts).sort((a, b) => b[1] - a[1]);
    return { node, path, counts, fallback: Boolean(path.length && path.at(-1).fallback) };
  }

  function collectRules(node, conds = [], out = []) {
    if (!node.children) {
      out.push({ conds, label: node.label, n: node.n, confidence: node.counts[node.label] / node.n });
      return out;
    }
    for (const [value, child] of Object.entries(node.children)) {
      collectRules(child, conds.concat([[node.feature, value]]), out);
    }
    return out;
  }

  /* ---------------- 渲染 ---------------- */
  function render() {
    const { rows, z } = inferBN();
    const top = rows[0];

    $("bnTop").textContent = top.n;
    $("bnConf").textContent = `${(top.p * 100).toFixed(1)}% · 其余 ${(100 - top.p * 100).toFixed(1)}%`;
    $("bars").innerHTML = rows.map((r, i) => `
      <div class="bar-row ${i === 0 ? "top" : ""}">
        <span class="nm">${r.n}</span>
        <span class="bar-track"><span class="bar-fill" style="width:${r.p < 0.001 ? 0 : (r.p * 100).toFixed(2)}%;background:${r.color}"></span></span>
        <span class="pc">${(r.p * 100).toFixed(1)}%</span>
      </div>`).join("");

    const observed = Object.keys(state.ev).length;
    $("zline").textContent = `Z = P(证据) = ${z.toExponential(3)} · 已观测 ${observed} / 16 项二元证据，其余按“不知道”求和消元。`;

    const t = predictTree();
    $("treeTop").textContent = labelName[t.node.label];
    $("treeConf").textContent = `叶节点置信度 ${(t.node.counts[t.node.label] / t.node.n * 100).toFixed(1)}% · 覆盖 ${t.node.n} 条训练样本`;
    $("treePath").innerHTML = t.path.length ? t.path.map((s, i) => `
      <li class="${i === t.path.length - 1 ? "ok" : ""}">
        <span class="feat">${featName[s.feature] || s.feature}</span>
        <span class="val">${showVal(s.value)}</span>
        ${s.fallback ? '<span class="fb">该特征未观测或训练中未见，停在当前节点并回退到多数类</span>' : ""}
      </li>`).join("") : '<li class="ok">根节点直接给出分类</li>';
    $("treeNote").textContent = t.fallback
      ? "路径在缺失特征处中断：这是决策树处理未知值的回退策略。"
      : `树规模：${M.treeSize.nodes} 节点 / ${M.treeSize.leaves} 叶 / 深度 ${M.treeSize.depth}。`;
    $("treeDist").innerHTML = t.counts.map(([k, c]) =>
      `<span>${labelName[k]} <b>${c}</b></span>`).join("");

    const rules = collectRules(M.tree);
    $("ruleCount").textContent = `${rules.length} 条叶规则 · 训练集 4,000 例`;
    $("ruleBody").innerHTML = rules.map(r => {
      const cond = r.conds.map(([f, v]) =>
        `${featName[f] || f} = ${f === "age" || f === "sex" ? v : valText(Number(v))}`
      ).join(" ∧ ") || "TRUE";
      return `<tr><td>IF ${cond}</td><td>${labelName[r.label]}</td><td>${r.n}</td><td>${(r.confidence * 100).toFixed(0)}%</td></tr>`;
    }).join("");
  }

  /* ---------------- 病例与事件 ---------------- */
  function loadCase(c) {
    state.ev = {};
    for (const f of M.features) state.ev[f.k] = c.x[f.k];
    state.age = c.x.age;
    state.sex = c.x.sex;
    $("age").value = state.age;
    $("sex").value = state.sex;
    $("caseInfo").textContent = `已载入 ${c.id} · 真实标签：${labelName[c.label]}（仅用于教学对照）`;
    syncTri();
    render();
  }

  function renderCases() {
    $("caseStrip").innerHTML = M.cases.map((c, i) =>
      `<button data-i="${i}" title="${c.id} · 真实标签 ${labelName[c.label]}">` +
      `${short[c.label] || labelName[c.label]} · ${c.id.split("-")[1]}</button>`
    ).join("");
    $("caseStrip").querySelectorAll("button").forEach(btn => {
      btn.addEventListener("click", () => loadCase(M.cases[Number(btn.dataset.i)]));
    });
  }

  $("reset").addEventListener("click", () => {
    state.ev = {};
    syncTri();
    render();
  });
  $("age").addEventListener("change", e => { state.age = e.target.value; render(); });
  $("sex").addEventListener("change", e => { state.sex = e.target.value; render(); });

  renderCases();
  renderEvidence();
  // 默认载入第一条病例；支持 ?case=序号&hide=E_123,E_201 便于复现实验截图。
  const params = new URLSearchParams(location.search);
  const initial = Number(params.get("case"));
  loadCase(M.cases[Number.isInteger(initial) && M.cases[initial] ? initial : 0]);
  const hide = (params.get("hide") || "").split(",").filter(Boolean);
  if (hide.length) {
    hide.forEach(key => delete state.ev[key]);
    syncTri();
    render();
  }
})();

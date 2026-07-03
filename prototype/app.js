const decisions = [
  {
    title: "是否购买 Mac mini M4",
    type: "购物",
    status: "等待验证",
    confidence: 78,
    action: "等待并验证使用频率",
    reportTitle: "建议等待 14 天，再决定是否购买 Mac mini M4",
    principle: "表层问题不是“要不要买一台新电脑”，而是“当前设备是否已经明显限制每天的开发效率，以及这笔支出是否能用稳定使用频率抵消后悔风险”。"
  },
  {
    title: "东京旅行预算方案",
    type: "旅行",
    status: "有条件执行",
    confidence: 84,
    action: "选择 5 天低压力路线",
    reportTitle: "建议选择 5 天低压力路线，不追求打满景点",
    principle: "真正目标不是“去最多地方”，而是用可承受预算换一次恢复感强、节奏舒服、后悔率低的旅行。"
  },
  {
    title: "是否纳入股票观察",
    type: "投资",
    status: "只观察",
    confidence: 71,
    action: "不交易，只建立观察条件",
    reportTitle: "当前不建议交易，只允许纳入观察列表",
    principle: "核心问题不是“会不会涨”，而是你是否拥有可证伪假设、仓位纪律和退出条件。缺少这些时，默认动作是不交易。"
  },
  {
    title: "申请表材料检查",
    type: "表单",
    status: "需确认",
    confidence: 88,
    action: "标红不确定字段",
    reportTitle: "建议先补齐官方信息，再提交申请表",
    principle: "真正目标不是“尽快填完”，而是用最小返工成本提高一次通过率，同时避免编造或误填事实。"
  }
];

const decisionList = document.querySelector("#decisionList");
const reportTitle = document.querySelector("#reportTitle");
const confidenceValue = document.querySelector("#confidenceValue");
const defaultAction = document.querySelector("#defaultAction");
const principleText = document.querySelector("#principleText");
const goalInput = document.querySelector("#goalInput");
const runButton = document.querySelector("#runButton");
const fatherSlider = document.querySelector("#fatherSlider");
const motherSlider = document.querySelector("#motherSlider");
const fatherValue = document.querySelector("#fatherValue");
const motherValue = document.querySelector("#motherValue");

let activeDecision = 0;

function renderDecisions() {
  decisionList.innerHTML = decisions
    .map((decision, index) => `
      <button class="decision-button ${index === activeDecision ? "active" : ""}" type="button" data-index="${index}">
        <div class="decision-title">${decision.title}</div>
        <div class="decision-meta">
          <span>${decision.type}</span>
          <span>${decision.status}</span>
        </div>
      </button>
    `)
    .join("");
}

function renderReport(index) {
  const decision = decisions[index];
  reportTitle.textContent = decision.reportTitle;
  confidenceValue.textContent = `${decision.confidence}%`;
  defaultAction.textContent = decision.action;
  principleText.textContent = decision.principle;
  goalInput.value = `目标：${decision.title}`;
}

decisionList.addEventListener("click", (event) => {
  const button = event.target.closest(".decision-button");
  if (!button) return;
  activeDecision = Number(button.dataset.index);
  renderDecisions();
  renderReport(activeDecision);
});

document.querySelectorAll(".mode-pill").forEach((button) => {
  button.addEventListener("click", () => {
    document.querySelectorAll(".mode-pill").forEach((item) => item.classList.remove("active"));
    button.classList.add("active");
  });
});

document.querySelectorAll(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
    document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.remove("active"));
    tab.classList.add("active");
    document.querySelector(`#${tab.dataset.tab}Panel`).classList.add("active");
  });
});

function bindSlider(slider, output) {
  slider.addEventListener("input", () => {
    output.textContent = slider.value;
    const confidence = Math.round((Number(fatherSlider.value) * 0.45) + (Number(motherSlider.value) * 0.35) + 15);
    confidenceValue.textContent = `${Math.min(confidence, 96)}%`;
  });
}

bindSlider(fatherSlider, fatherValue);
bindSlider(motherSlider, motherValue);

runButton.addEventListener("click", () => {
  const customGoal = goalInput.value.trim();
  if (!customGoal) return;
  reportTitle.textContent = "已生成新的双人格决策报告草稿";
  defaultAction.textContent = "先验证关键假设";
  confidenceValue.textContent = "74%";
  principleText.textContent = "Agent 已把你的目标重定义为底层需求，并准备用爸爸视角审查风险、妈妈视角理解真实动机，最后生成可交互的专业决策报告。";
});

document.querySelector("#newDecisionButton").addEventListener("click", () => {
  goalInput.value = "";
  goalInput.focus();
});

document.querySelector("#memoryButton").addEventListener("click", () => {
  document.querySelectorAll(".tab").forEach((item) => item.classList.remove("active"));
  document.querySelectorAll(".tab-panel").forEach((panel) => panel.classList.remove("active"));
  document.querySelector('[data-tab="memory"]').classList.add("active");
  document.querySelector("#memoryPanel").classList.add("active");
});

renderDecisions();
renderReport(activeDecision);

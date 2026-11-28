import { can, esc, table } from "../ui.js";
import { pressApi } from "./api.js";
import { action, chooser, feedback, intro, plateTag, show, values } from "./layout.js";
import { paperNames } from "./labels.js";
import { keep, pick } from "./state.js";

function sampleForm() {
  return `<form data-sample-form class="press-form">
    <label>留样编号<input name="code" placeholder="A-06" maxlength="20" required></label>
    <label>纸样<select name="paper">${Object.entries(paperNames).map(([code, label]) => `<option value="${code}">${label}</option>`).join("")}</select></label>
    <label>压痕深度（μm）<input name="depth_um" type="number" min="20" max="900" step=".01" required></label>
    <label>横向位移（mm）<input name="lateral_mm" type="number" min="-10" max="10" step=".001" required></label>
    <label>排针偏差（mm）<input name="pin_mm" type="number" min="-10" max="10" step=".001" required></label>
    <button>记入留样簿</button>
  </form>`;
}

function addPlateForm() {
  return `<details><summary>登记另一块版</summary><form data-plate-form class="press-form">
    <label>印版编号<input name="code" maxlength="20" placeholder="C-25" required></label>
    <label>作品题名<input name="title" maxlength="100" required></label>
    <label>存放架位<input name="rack" maxlength="40" required></label>
    <label>宽（mm）<input name="width_mm" type="number" min="20" max="650" step=".1" required></label>
    <label>高（mm）<input name="height_mm" type="number" min="20" max="650" step=".1" required></label>
    <button>保存印版</button></form></details>`;
}

function requestId() {
  return globalThis.crypto?.randomUUID?.()
    ?? `${Date.now()}-${Math.random().toString(16).slice(2)}`;
}

function reassignForm(active, samples, plates) {
  const targets = plates.filter(plate => plate.code !== active.code);
  if (!samples.length || !targets.length) return "";
  return `<details data-reassign-box data-request-id="${esc(requestId())}">
    <summary>改归记错的压痕（出册员）</summary>
    <form data-reassign class="press-form">
      <label>压痕样号<select name="sample_code">${samples.map(row =>
        `<option value="${esc(row.code)}">${esc(row.code)} · ${paperNames[row.paper]}</option>`).join("")}</select></label>
      <label>改归到<select name="to_plate">${targets.map(plate =>
        `<option value="${esc(plate.code)}">${esc(plate.code)} · ${esc(plate.title)}</option>`).join("")}</select></label>
      <button>整枚改归</button>
    </form>
    <p class="paper-note">改归后两版都按各自留样重算分簇；目标版已有同号样会整笔退回。</p>
  </details>`;
}

export async function sampling(root) {
  const plates = await pressApi.plates();
  const active = pick("plate", plates, "C-14");
  const detail = active ? await pressApi.samples(active.code) : null;
  const editable = can("operator", "admin");
  const reassigner = can("admin");
  root.classList.add("press-work");
  root.innerHTML = intro("压印档案", "留样采集", "记录针位和压深，让早班与晚班可以复刻同一次装版。")
    + `<div class="press-layout"><section>
    ${chooser("打开印版", "plate", plates, active)}
    ${plateTag(detail?.plate)}
    <h2>原始压痕</h2>
    ${table(["样号", "纸样", "压深 μm", "横移 mm", "排针 mm"], (detail?.samples ?? []).map(row =>
      [row.code, paperNames[row.paper], row.depth_um, row.lateral_mm, row.pin_mm]))}
    </section><aside class="press-pane"><h2>添加压痕</h2>
    ${active && editable ? sampleForm() : "<p>选择一块已登记的印版开始留样。</p>"}
    ${editable ? addPlateForm() : ""}
    ${reassigner ? reassignForm(active, detail?.samples ?? [], plates) : ""}
    ${feedback}</aside></div>`;
  root.querySelector("[data-choose]").onchange = async event => {
    keep("plate", event.target.value);
    try { await sampling(root); }
    catch (error) { show(root, error.message); }
  };
  const record = root.querySelector("[data-sample-form]");
  if (record) record.onsubmit = action(root, record.querySelector("button"), async () => {
    const raw = values(record);
    const result = await pressApi.addSample(active.code, raw);
    await sampling(root);
    show(root, raw.code + " 已记入，测量版次 R" + result.revision);
  });
  const create = root.querySelector("[data-plate-form]");
  if (create) create.onsubmit = action(root, create.querySelector("button"), async () => {
    const plate = await pressApi.addPlate(values(create));
    keep("plate", plate.code);
    await sampling(root);
    show(root, "已登记 " + plate.code);
  });
  const move = root.querySelector("[data-reassign]");
  if (move) move.onsubmit = action(root, move.querySelector("button"), async () => {
    const raw = values(move);
    const box = move.closest("[data-reassign-box]");
    const result = await pressApi.reassign(active.code, raw.sample_code, {
      to_plate: raw.to_plate, request_id: box.dataset.requestId,
    });
    await sampling(root);
    const groups = result.groups;
    const note = result.replayed ? "这笔改归此前已完成，未重复转记。" :
      `${result.sample} 已从 ${result.from_plate} 转至 ${result.to_plate}，两版分簇已失效并按留样重算。` +
      (groups ? ` ${result.from_plate} R${groups[result.from_plate].revision} 得 ${groups[result.from_plate].groups} 簇，` +
        `${result.to_plate} R${groups[result.to_plate].revision} 得 ${groups[result.to_plate].groups} 簇。` : "");
    show(root, note);
  });
}

import { can, esc } from "../ui.js";
import { pressApi } from "./api.js";
import { action, chooser, feedback, intro, show, values } from "./layout.js";
import { binderStates } from "./labels.js";
import { folio } from "./sheet.js";
import { keep, pick, selectedImprint } from "./state.js";

const bookForm = `<details><summary>建立另一册</summary><form data-new-book class="press-form">
  <label>册号<input name="code" maxlength="20" placeholder="B-27" required></label>
  <label>交接主题<input name="title" maxlength="100" required></label>
  <label>班次日期<input name="shift_date" type="date" required></label>
  <button>建立拼版册</button>
</form></details>`;

export async function binding(root) {
  const [books, plates] = await Promise.all([pressApi.books(), pressApi.plates()]);
  const chosen = pick("book", books, "B-26");
  const plate = pick("plate", plates, "C-14");
  const [draft, measured] = await Promise.all([pressApi.book(chosen.code), pressApi.samples(plate.code)]);
  const {binder, entries} = draft;
  const eligible = measured.samples.filter(row => row.label !== null && row.label >= 0);
  const picked = selectedImprint(eligible);
  const writable = can("operator", "admin");
  const editable = writable && binder.state === "draft";
  root.classList.add("press-work");
  root.innerHTML = intro("代表留样", "拼版台", "每块印版为本册留一枚簇内代表，交接单会带上架位和版次。")
    + `<div class="press-layout"><section>
      ${chooser("打开拼版册", "book", books, binder)}
      <h2>${esc(binder.title)} · ${binderStates[binder.state]}</h2>
      <p class="paper-note">${esc(binder.shift_date)} ｜ ${entries.length} 块印版</p>
      ${entries.map(entry => folio(entry, editable)).join("") || '<p class="empty">册页为空。先从已辨识的簇中选择一枚可复刻的压痕。</p>'}
      ${editable && can("admin") ? '<button id="issue-book">签发拼版册</button>' : ""}
      ${binder.state === "issued" ? '<a class="button" href="/#handover">看交接册</a>' : ""}
    </section><aside class="press-pane"><h2>编排代表</h2>
    ${chooser("压印版", "plate", plates, measured.plate)}
    ${editable && eligible.length ? `<form data-reserve class="press-form">
      <label>簇内压痕<select name="sample_code">${eligible.map(row => `<option value="${esc(row.code)}"
        ${row.code === picked?.code ? "selected" : ""}>${esc(row.code)} · 簇 ${row.label + 1}</option>`).join("")}</select></label>
      <label>下班提示<input name="note" placeholder="靠右挡块，棉纸两张" maxlength="200" required></label>
      <button>纳入本册</button>
    </form>` : editable ? '<p>这块版当前没有簇内代表，<a href="/#density">前往密度描线</a>。</p>' : '<p>当前只可查阅本册。</p>'}
    ${writable ? bookForm : ""}${feedback}
    </aside></div>`;
  for (const select of root.querySelectorAll("[data-choose]")) select.onchange = async event => {
    keep(select.dataset.choose, event.target.value);
    if (select.dataset.choose === "plate") keep("imprint", "");
    try { await binding(root); }
    catch (error) { show(root, error.message); }
  };
  const complete = (control, operation, message) => action(root, control, async () => {
    await operation();
    await binding(root);
    show(root, message);
  });
  const add = root.querySelector("[data-reserve]");
  if (add) add.onsubmit = complete(add.querySelector("button"), () =>
    pressApi.reserve(binder.code, {...values(add), plate_code: plate.code, revision: measured.plate.measurement_revision}),
  "已纳入本册。");
  for (const button of root.querySelectorAll("[data-remove]")) {
    button.onclick = complete(button, () => pressApi.remove(binder.code, button.dataset.remove), "已撤下，可替换其他代表。");
  }
  const issue = root.querySelector("#issue-book");
  if (issue) issue.onclick = complete(issue, () => pressApi.issue(binder.code), "拼版册已签发。");
  const create = root.querySelector("[data-new-book]");
  if (create) create.onsubmit = complete(create.querySelector("button"), async () => {
    const next = await pressApi.addBook(values(create));
    keep("book", next.code);
  }, "新册已经建立。");
}

export function pick(type, rows, fallback) {
  return rows.find(row => row.code === sessionStorage.getItem("plate." + type))
    ?? rows.find(row => row.code === fallback) ?? rows[0];
}
export function keep(type, value) {
  sessionStorage.setItem("plate." + type, value);
}
export function selectedImprint(rows) {
  return rows.find(row => row.code === sessionStorage.getItem("plate.imprint"))
    ?? rows.find(row => row.label >= 0 && row.label !== null) ?? rows[0];
}

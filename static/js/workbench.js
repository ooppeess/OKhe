"use strict";
const el = id => document.getElementById(id);
let token = "";
let busy = false;
const selected = () => el("cases").value;
async function api(path, options = {}) {
    const response = await fetch(path, {...options, headers: {
        "X-OKhe-Token": token, ...(options.headers || {})
    }, cache: "no-store"});
    const data = await response.json();
    if (!response.ok) throw new Error(typeof data.detail === "string" ? data.detail : "请求失败");
    return data;
}
async function rows() {
    el("rows").replaceChildren();
    el("summary").textContent = "";
    const id = selected();
    if (!id) return;
    const data = await api("/api/cases/" + encodeURIComponent(id) + "/transactions");
    if (id !== selected()) return;
    for (const row of data.rows) {
        const tr = document.createElement("tr");
        for (const value of [row.transaction_time, row.transaction_id,
            ({IN:"收入",OUT:"支出",OTHER:"其他"})[row.direction], row.amount_yuan, row.source_row]) {
            const td = document.createElement("td");
            td.textContent = String(value);
            tr.append(td);
        }
        el("rows").append(tr);
    }
    el("summary").textContent = data.truncated ? "仅显示前100条，非完整流水统计。" : "共 " + data.rows.length + " 条流水";
}
async function cases(preferred = selected()) {
    const data = await api("/api/cases");
    el("cases").replaceChildren();
    for (const item of data) {
        const option = document.createElement("option");
        option.value = item.id;
        option.textContent = item.name + (item.archived ? "（已归档）" : "");
        el("cases").append(option);
    }
    if (data.some(x => x.id === preferred)) el("cases").value = preferred;
    await rows();
}
async function run(action) {
    if (busy) return;
    busy = true;
    const controls = document.querySelectorAll("button,select,input");
    controls.forEach(x => x.disabled = true);
    try { await action(); }
    catch (error) { el("status").textContent = error.message; }
    finally { busy = false; controls.forEach(x => x.disabled = false); }
}
el("create").onclick = () => run(async () => {
    const data = await api("/api/cases", {method:"POST",headers:{"Content-Type":"application/json"},
        body:JSON.stringify({name:el("name").value})});
    await cases(data.id);
    el("status").textContent = "案件已创建";
});
el("archive").onclick = () => run(async () => {
    if (!selected()) throw new Error("请选择案件");
    await api("/api/cases/" + encodeURIComponent(selected()) + "/archive", {method:"POST"});
    await cases();
    el("status").textContent = "已归档";
});
el("cases").onchange = () => run(rows);
el("import").onclick = () => run(async () => {
    const file = el("file").files[0];
    if (!selected() || !file) throw new Error("请选择案件和文件");
    if (file.size > 10 * 1024 * 1024) throw new Error("文件超过10 MiB");
    const result = await api("/api/cases/" + encodeURIComponent(selected()) + "/import",
        {method:"POST",headers:{"Content-Type":"application/octet-stream",
            "X-Filename":encodeURIComponent(file.name),"X-Encoding":el("encoding").value},body:file});
    el("status").textContent = "导入成功：" + result.count + " 条";
    await rows();
});
run(async () => { token = (await api("/api/session")).token; await cases(); });

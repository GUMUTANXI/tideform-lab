"use strict";
const form = document.querySelector("form");
const en = form.dataset.lang === "en";
const note = form.querySelector("output");
const submit = form.querySelector("button");
form.elements.topic.value = location.pathname.split("/")[4] || "sample";
let last = "",
  id = "";
form.addEventListener("submit", async (e) => {
  e.preventDefault();
  if (submit.disabled) return;
  const data = {
    industry: form.dataset.industry,
    lang: form.dataset.lang,
    market: form.elements.market.value,
    topic: form.elements.topic.value,
    quantity: Number(form.elements.quantity.value),
    consent: form.elements.consent.checked,
  };
  if (JSON.stringify(data) !== last) {
    last = JSON.stringify(data);
    id = crypto.randomUUID();
  }
  data.request_id = id;
  note.textContent = en ? "Saving…" : "记录中…";
  submit.disabled = true;
  const fields = [...form.querySelectorAll("select, input")];
  for (const input of fields) input.disabled = true;
  try {
    const response = await fetch("/api/harbor/inquire", {
      method: "POST",
      body: JSON.stringify(data),
      headers: { "Content-Type": "application/json", "X-Tide-Action": "lab-v1" },
    });
    const row = await response.json();
    if (!response.ok) throw Error(row.error);
    note.textContent = row.message + " · " + row.receipt;
    submit.textContent = en ? "Recorded" : "已记录";
  } catch (e) {
    note.textContent = en ? "Please check the fields and try again." : e.message;
    submit.disabled = false;
  } finally {
    for (const input of fields) input.disabled = false;
  }
});
form.addEventListener("change", () => {
  if (note.textContent && !form.elements.quantity.disabled) {
    note.textContent = "";
    submit.disabled = false;
    if (id) submit.textContent = en ? "Save demo inquiry" : "记录模拟询盘";
  }
});

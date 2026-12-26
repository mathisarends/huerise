const byId = (id) => document.getElementById(id);
const editor = byId("editor");
const fields = editor.elements;
const week = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"];
const dayName = (code) => code[0].toUpperCase() + code.slice(1);
const homeZone = Intl.DateTimeFormat().resolvedOptions().timeZone || "UTC";
const durationText = (seconds) => (seconds % 60 ? seconds + " sec" : seconds / 60 + " min");
const message = (text) => {
  byId("notice").textContent = text;
};

let token = "";
let alarms = [];
let profiles = [];
let scenes = [];
let editing;
let immediate = false;
let discoveryNote = "";

function disconnect(reason = "") {
  token = "";
  alarms = [];
  profiles = [];
  scenes = [];
  byId("dashboard").hidden = byId("disconnect").hidden = true;
  byId("welcome").hidden = false;
  byId("dialog").close();
  byId("confirm").close();
  byId("alarms").replaceChildren();
  byId("loginError").textContent = reason;
  byId("key").value = "";
  byId("key").focus();
}

async function request(path, method = "GET", data) {
  const key = token;
  const response = await fetch("/api/v1/" + path, {
    method,
    headers: {
      Authorization: "Bearer " + key,
      ...(data ? { "Content-Type": "application/json" } : {}),
    },
    body: data ? JSON.stringify(data) : undefined,
    cache: "no-store",
    redirect: "error",
  });
  if (key !== token) throw new Error("Disconnected");
  if (response.status === 401) {
    disconnect("Check the Huerise API key and try again.");
    throw new Error("Connection refused");
  }
  if (response.status === 204) return;
  const result = await response.json();
  if (!response.ok) throw new Error(result.detail || result.issues?.[0]?.message || result.title);
  return result;
}

async function busy(button, action, report = message) {
  if (button.disabled) return;
  button.disabled = true;
  try {
    await action();
  } catch (error) {
    report(error.message);
  } finally {
    button.disabled = false;
  }
}

function localTime(instant, zone, date = false) {
  const options = { timeZone: zone, hour: "2-digit", minute: "2-digit", hourCycle: "h23" };
  if (date) Object.assign(options, { weekday: "short", day: "numeric", month: "short" });
  try {
    return new Intl.DateTimeFormat("en-GB", options).format(new Date(instant));
  } catch {
    return instant;
  }
}

function targetLabel(alarm) {
  const scene = scenes.find((item) => item.id === alarm.scene);
  const title = scene ? [scene.group, scene.name].filter(Boolean).join(" / ") : alarm.scene;
  return alarm.profile ? alarm.profile + " · " + title : title;
}

function confirmAction(title, detail, action, operation) {
  byId("confirmText").textContent = title;
  byId("confirmDetail").textContent = detail;
  byId("proceed").textContent = action;
  byId("proceed").onclick = () => {
    byId("confirm").close();
    operation();
  };
  byId("confirm").showModal();
}

function card(alarm) {
  const node = byId("alarm").content.firstElementChild.cloneNode(true);
  const label = alarm.wakeTime.endsWith(":00") ? alarm.wakeTime.slice(0, 5) : alarm.wakeTime;
  const name =
    alarm.onDate ||
    week
      .filter((day) => alarm.weekdays.includes(day))
      .map(dayName)
      .join(" · ");
  const url = "alarms/" + alarm.id;
  node.querySelector("h3").textContent = label;
  node.querySelector(".days").textContent = name;
  node.querySelector(".target").textContent =
    targetLabel(alarm) + " · " + durationText(alarm.durationSeconds);
  node.querySelector(".when").textContent = alarm.enabled
    ? "Starts " + localTime(alarm.nextStartAt, alarm.timezone, true) + " · " + alarm.timezone
    : "Inactive · " + alarm.timezone;
  if (alarm.lastResult) {
    const outcome = node.querySelector(".outcome");
    outcome.textContent =
      dayName(alarm.lastResult) + " · " + localTime(alarm.lastWakeAt, alarm.timezone, true);
    outcome.classList.toggle("danger", ["failed", "missed"].includes(alarm.lastResult));
  }
  const toggle = node.querySelector(".toggle");
  toggle.setAttribute("aria-label", "Enable alarm at " + label);
  toggle.setAttribute("aria-checked", String(alarm.enabled));
  toggle.onclick = () =>
    busy(toggle, async () => {
      await request(url, "PATCH", { enabled: !alarm.enabled });
      await refresh(alarm.enabled ? "Alarm paused." : "Alarm enabled.");
    });
  node.querySelector(".edit").onclick = () => openEditor(alarm);
  const skip = node.querySelector(".skip");
  skip.hidden = !alarm.enabled;
  skip.onclick = () =>
    confirmAction(
      "Skip this sunrise?",
      localTime(alarm.nextWakeAt, alarm.timezone, true) + " · " + alarm.timezone,
      "Skip next",
      () =>
        busy(skip, async () => {
          await request(url + "/skip-next", "POST");
          await refresh("Skipped the next sunrise.");
        }),
    );
  const remove = node.querySelector(".remove");
  remove.onclick = () =>
    confirmAction("Delete this alarm?", label + " · " + name + " · " + targetLabel(alarm), "Delete", () =>
      busy(remove, async () => {
        await request(url, "DELETE");
        await refresh("Alarm deleted.");
      }),
    );
  return node;
}

function render() {
  const next = alarms.find((item) => item.enabled);
  byId("nextTime").classList.toggle("idle", !next);
  byId("nextTime").textContent = next ? localTime(next.nextWakeAt, next.timezone) : "No alarm set";
  byId("nextLabel").textContent = next ? "Next wake time" : "Next sunrise";
  byId("nextDetail").textContent = next
    ? "Starts " + localTime(next.nextStartAt, next.timezone, true) + " · " + next.timezone
    : "Start now or set a wake time below.";
  byId("alarms").replaceChildren(...alarms.map(card));
  byId("empty").hidden = alarms.length > 0;
}

async function refresh(note = "") {
  alarms = await request("alarms");
  render();
  message(note);
}

async function discover() {
  const [known, available] = await Promise.allSettled([request("profiles"), request("scenes")]);
  if (!token) return;
  profiles = known.value || [];
  scenes = available.value || [];
  discoveryNote = [known, available]
    .filter((r) => r.status === "rejected")
    .map((r) => r.reason.message)
    .join(" ");
  render();
}

byId("login").onsubmit = (event) => {
  event.preventDefault();
  busy(
    event.submitter,
    async () => {
      token = byId("key").value.trim();
      await refresh();
      byId("key").value = "";
      byId("welcome").hidden = true;
      byId("dashboard").hidden = byId("disconnect").hidden = false;
      await discover();
    },
    (error) => {
      if (token) disconnect(error);
    },
  );
};
byId("disconnect").onclick = () => disconnect();
byId("refresh").onclick = () =>
  busy(byId("refresh"), async () => {
    await refresh();
    await discover();
  });
byId("create").onclick = () => openEditor();
byId("start").onclick = () => openEditor(undefined, true);
document.querySelectorAll(".close").forEach((button) => {
  button.onclick = () => button.closest("dialog").close();
});

for (const zone of Intl.supportedValuesOf?.("timeZone") || []) {
  byId("zones").append(new Option(zone, zone));
}
for (const day of week) {
  const label = document.createElement("label");
  const input = document.createElement("input");
  input.type = "checkbox";
  input.name = "weekdays";
  input.value = day;
  label.append(input, dayName(day));
  byId("days").append(label);
}

function setDuration(seconds) {
  fields.unit.value = seconds % 60 === 0 ? "60" : "1";
  fields.duration.value = seconds / Number(fields.unit.value);
}

function syncForm() {
  const weekly = fields.mode.value === "weekly";
  byId("dateField").hidden = fields.onDate.disabled = weekly;
  byId("days").hidden = !weekly;
  const manual = fields.source.value === "manual";
  byId("manual").hidden = !manual;
  fields.scene.required = manual;
  fields.duration.max = 6000 / Number(fields.unit.value);
  const seconds = Number(fields.duration.value) * Number(fields.unit.value);
  byId("timing").textContent = immediate
    ? "The lights will dim to 1% and brighten over " + durationText(seconds) + "."
    : "Full brightness at the wake time. If the fade window has begun, the lights will start now.";
}

function openEditor(alarm, startNow = false) {
  editing = alarm;
  immediate = startNow;
  editor.reset();
  byId("editError").textContent = "";
  byId("dialogTitle").textContent = startNow ? "Start a sunrise" : alarm ? "Edit alarm" : "New alarm";
  byId("submit").textContent = startNow
    ? "Start now"
    : alarm?.enabled === false
      ? "Save as inactive"
      : "Save alarm";
  byId("schedule").hidden = byId("schedule").disabled = startNow;
  fields.wakeTime.value = alarm?.wakeTime || "07:30";
  fields.timezone.value = alarm?.timezone || homeZone;
  const tomorrow = new Date();
  tomorrow.setDate(tomorrow.getDate() + 1);
  fields.onDate.value = alarm?.onDate || tomorrow.toLocaleDateString("sv-SE");
  fields.mode.value = alarm?.weekdays.length ? "weekly" : "once";
  byId("days")
    .querySelectorAll("input")
    .forEach((input) => {
      input.checked = (alarm?.weekdays || week.slice(0, 5)).includes(input.value);
    });
  const source = fields.source;
  source.replaceChildren();
  if (alarm) source.add(new Option("Saved · " + targetLabel(alarm), "saved"));
  for (const profile of profiles)
    source.add(new Option("Profile · " + profile.name, "profile:" + profile.name));
  for (const scene of scenes)
    source.add(new Option([scene.group, scene.name].filter(Boolean).join(" / "), "scene:" + scene.id));
  source.add(new Option("Enter a scene manually", "manual"));
  const preferred = profiles.find((p) => p.default);
  if (!alarm && preferred) source.value = "profile:" + preferred.name;
  setDuration(alarm?.durationSeconds || preferred?.durationSeconds || profiles[0]?.durationSeconds || 1800);
  byId("sourceNote").textContent = discoveryNote;
  syncForm();
  byId("dialog").showModal();
}

fields.source.onchange = () => {
  const profile = profiles.find((p) => "profile:" + p.name === fields.source.value);
  if (profile) setDuration(profile.durationSeconds);
  if (fields.source.value === "saved") setDuration(editing.durationSeconds);
  syncForm();
};
editor.oninput = syncForm;
editor.onsubmit = (event) => {
  event.preventDefault();
  busy(
    event.submitter,
    async () => {
      const data = new FormData(editor);
      const body = { durationSeconds: Number(data.get("duration")) * Number(data.get("unit")) };
      const source = fields.source.value;
      if (source === "manual") body.scene = fields.scene.value.trim();
      if (source.startsWith("profile:")) body.profile = source.slice(8);
      if (source.startsWith("scene:")) body.scene = source.slice(6);
      if (immediate) {
        const result = await request("sunrises", "POST", body);
        byId("dialog").close();
        message(
          "Sunrise started. Full brightness at " + localTime(result.endsAt, homeZone) + " · " + homeZone,
        );
        return;
      }
      body.wakeTime = fields.wakeTime.value;
      body.timezone = fields.timezone.value.trim();
      if (fields.mode.value === "weekly") {
        body.weekdays = data.getAll("weekdays");
        if (!body.weekdays.length) throw new Error("Select at least one weekday.");
      } else {
        body.onDate = fields.onDate.value;
      }
      await request(editing ? "alarms/" + editing.id : "alarms", editing ? "PATCH" : "POST", body);
      byId("dialog").close();
      await refresh("Alarm saved.");
    },
    (text) => {
      if (byId("dialog").open) byId("editError").textContent = text;
      else message(text);
    },
  );
};

setInterval(async () => {
  if (!token || document.hidden || document.querySelector("dialog[open]") || byId("dashboard").hidden) return;
  try {
    const current = await request("alarms");
    if (JSON.stringify(alarms) !== JSON.stringify(current)) {
      alarms = current;
      render();
    }
  } catch (error) {
    message(error.message);
  }
}, 30000);

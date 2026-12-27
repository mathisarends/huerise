"use strict";

const $ = id => document.getElementById(id);
const icon = name => `<svg aria-hidden="true"><use href="#${name}"/></svg>`;
const dot = '<span class="dot">·</span>';
const scenes = {
  dawn: { name: "Morgenrot", brightness: 85, glow: "#ffe799", filter: "none" },
  honey: { name: "Goldstunde", brightness: 70, glow: "#ffd572", filter: "sepia(.32) saturate(1.45)" },
  mist: { name: "Lavendel", brightness: 60, glow: "#e5b3ff", filter: "hue-rotate(-82deg) saturate(.85)" },
  blue: { name: "Morgenblau", brightness: 95, glow: "#ace0ff", filter: "hue-rotate(186deg) saturate(.7)" },
};
const weekdays = ["Mo", "Di", "Mi", "Do", "Fr", "Sa", "So"];
const defaults = {
  dark: true, speed: 12, snooze: 5, history: [],
  alarms: [
    { id: 1, name: "Arbeit", time: "07:30", days: [0,1,2,3,4], scene: "dawn", duration: 30, enabled: true },
    { id: 2, name: "Wochenende", time: "09:00", days: [5,6], scene: "honey", duration: 45, enabled: true },
    { id: 3, name: "Frühsport", time: "06:15", days: [1,3], scene: "mist", duration: 15, enabled: false },
  ],
};

const storageKey = "huerise.prototype.v1";
function load() {
  try {
    return JSON.parse(localStorage.getItem(storageKey)) || defaults;
  } catch {
    return defaults;
  }
}
const state = load();
function save() {
  try {
    localStorage.setItem(storageKey, JSON.stringify(state));
  } catch {
    notify("Änderungen bleiben nur bis zum Schließen erhalten.");
  }
}

function escapeText(value) {
  const span = document.createElement("span");
  span.textContent = value;
  return span.innerHTML;
}
const pad = n => String(n).padStart(2, "0");
const localDate = date => `${date.getFullYear()}-${pad(date.getMonth()+1)}-${pad(date.getDate())}`;
const minutes = time => Number(time.slice(0, 2)) * 60 + Number(time.slice(3));
function timeAt(value) {
  const m = (Math.floor(value) + 1440) % 1440;
  return `${pad(Math.floor(m / 60))}:${pad(m % 60)}`;
}

function nextWake(alarm, now) {
  if (!alarm.enabled) return null;
  if (alarm.date) {
    const wake = new Date(`${alarm.date}T${alarm.time}`);
    return wake > now ? wake : null;
  }
  for (let offset = 0; offset <= 14; offset++) {
    const wake = new Date(now);
    wake.setDate(now.getDate() + offset);
    wake.setHours(...alarm.time.split(":").map(Number), 0, 0);
    if (wake > now && alarm.days.includes((wake.getDay()+6) % 7) && wake.getTime() !== alarm.skip) {
      return wake;
    }
  }
  return null;
}

function nextAlarm(now) {
  return state.alarms.map(alarm => ({ alarm, wake: nextWake(alarm, now) }))
    .filter(item => item.wake).sort((a, b) => a.wake - b.wake)[0];
}

function repeatText(alarm) {
  if (alarm.date) return new Date(alarm.date + "T12:00").toLocaleDateString("de-DE", { day: "numeric", month: "short" });
  if (alarm.days.length === 7) return "Täglich";
  if (alarm.days.join() === "0,1,2,3,4") return "Mo – Fr";
  return alarm.days.map(i => weekdays[i]).join(", ");
}

function until(wake, now) {
  const tomorrow = new Date(now);
  tomorrow.setDate(now.getDate() + 1);
  let day = wake.toLocaleDateString("de-DE", { weekday: "long" });
  if (localDate(wake) === localDate(now)) day = "Heute";
  if (localDate(wake) === localDate(tomorrow)) day = "Morgen";
  const remaining = Math.ceil((wake - now) / 60000);
  const days = Math.floor(remaining / 1440);
  const hours = Math.floor(remaining / 60) % 24;
  const min = remaining % 60;
  const parts = [days && `${days} ${days === 1 ? "Tag" : "Tagen"}`, hours && `${hours} Std.`, min && !days && `${min} Min.`];
  return `${day}${dot}in ${parts.filter(Boolean).join(" ")}`;
}

const art = (scene, cls = "landscape") => `<img class="${cls}" src="assets/${scene}.webp" alt="">`;
const previewButton = `<button class="glass" data-action="preview">${icon("play")}Lichtvorschau</button>`;

function renderHero(now) {
  const next = nextAlarm(now);
  const hero = $("hero");
  hero.classList.toggle("empty", !next);
  if (!next) {
    hero.innerHTML = `${art("blue")}<h2>Kein aktiver Wecker</h2>
      <div class="hero-actions"><button class="glass" data-action="new">${icon("plus")}Wecker stellen</button></div>`;
    return;
  }
  const { alarm, wake } = next;
  const start = new Date(wake - alarm.duration * 60000);
  hero.dataset.id = alarm.id;
  hero.innerHTML = `${art(alarm.scene)}
    <div class="hero-label">${icon("alarm")}Nächster Wecker</div>
    <button class="hero-time" data-action="time" aria-label="Weckzeit ${alarm.time} ändern">${alarm.time}</button>
    <p id="countdown">${until(wake, now)}</p>
    <div class="hero-actions">
      ${previewButton}
      ${alarm.date ? "" : `<button class="quiet" data-action="skip">${alarm.skip > now ? icon("history") + "Zurücknehmen" : icon("skip") + "Überspringen"}</button>`}
    </div>
    <div class="light-start">${icon("sunrise")}Licht ab ${pad(start.getHours())}:${pad(start.getMinutes())}</div>`;
}

function alarmRow(alarm) {
  const { id, enabled, time, scene, duration } = alarm;
  const name = escapeText(alarm.name);
  const skipped = alarm.skip > Date.now() ? new Date(alarm.skip).toLocaleDateString("de-DE", { weekday: "short" }) : "";
  return `<article class="alarm-row${enabled ? "" : " inactive"}" data-id="${id}">
    <div class="alarm-info">
      <button data-action="time" aria-label="Uhrzeit ${time} ändern" title="Uhrzeit ändern"><time>${time}</time></button>
      <button class="details" data-action="edit" title="Wecker bearbeiten">
        <span>${name}</span><small>${skipped ? skipped + " übersprungen" : repeatText(alarm)}</small>
      </button>
      <button class="scene-control" data-action="light" title="Licht bearbeiten" aria-label="${scenes[scene].name}, ${duration} Minuten bearbeiten">${art(scene, "swatch")}
        <span class="details"><span>${scenes[scene].name}</span><small>${duration} Min.</small></span>
      </button>
    </div>
    <button class="switch" role="switch" aria-checked="${enabled}" aria-label="Wecker um ${time}" data-action="toggle"></button>
    <button class="icon" data-action="options" aria-label="Optionen für ${time}">${icon("more")}</button>
  </article>`;
}

function renderAlarms() {
  const now = new Date();
  for (const alarm of state.alarms) {
    if (alarm.date && !nextWake(alarm, now)) alarm.enabled = false;
    if (alarm.skip <= now) delete alarm.skip;
  }
  renderHero(now);
  $("alarmList").innerHTML = state.alarms.map(alarmRow).join("") ||
    '<p class="empty-list">Stelle deinen ersten Lichtwecker mit „Neuer Wecker“.</p>';
}

function renderHistory() {
  $("events").innerHTML = state.history.map(entry => `<div class="event">
    <div>${art(entry.scene, "swatch")}<span class="details">
      <span>${escapeText(entry.title)}</span><small>${escapeText(entry.name)}${dot}${entry.time}</small>
    </span></div>
    <time>${new Date(entry.at).toLocaleString("de-DE", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" })}</time>
  </div>`).join("") || '<p class="empty-list">Hier erscheinen deine Lichtvorschauen und Änderungen an Weckern.</p>';
}

function record(title, alarm) {
  const { name, time, scene } = alarm;
  state.history.unshift({ title, name, time, scene, at: Date.now() });
  state.history.length = Math.min(state.history.length, 50);
  save();
  renderHistory();
}

let toastTimer;
function notify(message, undo) {
  const toast = $("toast");
  clearTimeout(toastTimer);
  toast.textContent = message;
  if (undo) {
    const button = document.createElement("button");
    button.textContent = "Rückgängig";
    button.onclick = () => { toast.hidden = true; undo(); };
    toast.append(button);
  }
  toast.hidden = false;
  toastTimer = setTimeout(() => { toast.hidden = true; }, 5500);
}

function changeAlarm(alarm, message, undo) {
  record(message, alarm);
  renderAlarms();
  notify(message, undo);
}

function switchView(view) {
  for (const section of document.querySelectorAll("main > section")) section.hidden = section.id !== view;
  for (const item of document.querySelectorAll("nav button")) {
    if (item.dataset.view === view) item.setAttribute("aria-current", "page");
    else item.removeAttribute("aria-current");
  }
  window.scrollTo(0, 0);
}

function applyTheme() {
  document.documentElement.dataset.theme = state.dark ? "dark" : "light";
  document.querySelector('meta[name="theme-color"]').content = state.dark ? "#101014" : "#f7f6f5";
  $("theme").innerHTML = icon(state.dark ? "sun" : "moon");
  $("theme").title = (state.dark ? "Hellen" : "Dunklen") + " Modus einschalten";
  $("theme").setAttribute("aria-label", $("theme").title);
  $("themeSwitch").setAttribute("aria-checked", state.dark);
}

$("theme").onclick = $("themeSwitch").onclick = () => {
  state.dark = !state.dark;
  applyTheme();
  save();
};
$("settingsButton").onclick = () => {
  $("speed").value = state.speed;
  $("snoozeLength").value = state.snooze;
  $("prefs").showModal();
};
$("speed").onchange = e => { state.speed = Number(e.target.value); save(); };
$("snoozeLength").onchange = e => { state.snooze = Number(e.target.value); save(); };

function showOptions(alarm) {
  $("optionsTitle").textContent = `${alarm.time} · ${alarm.name}`;
  $("options").dataset.id = alarm.id;
  const skip = alarm.enabled && !alarm.date;
  $("actions").innerHTML = `
    <button data-action="edit">${icon("edit")}Bearbeiten</button>
    <button data-action="preview">${icon("play")}Lichtvorschau</button>
    ${skip ? `<button data-action="skip">${icon("skip")}${alarm.skip > Date.now() ? "Überspringen aufheben" : "Nächstes Mal überspringen"}</button>` : ""}
    <button class="danger" data-action="delete">${icon("trash")}Wecker löschen</button>`;
  $("options").showModal();
}

function confirmDelete(alarm) {
  $("deleteSummary").innerHTML = `${art(alarm.scene)}<time>${alarm.time}</time>
    <span>${escapeText(alarm.name)}${dot}${repeatText(alarm)}</span>`;
  $("deleteHint").textContent = alarm.date
    ? "Dieser einmalige Wecker wird aus deiner Liste entfernt."
    : "Damit entfernst du auch alle Wiederholungen dieses Weckers.";
  $("deleteAlarm").onclick = () => {
    $("confirmDelete").close();
    $("editor").close();
    const index = state.alarms.indexOf(alarm);
    state.alarms.splice(index, 1);
    changeAlarm(alarm, "Wecker gelöscht", () => {
      state.alarms.splice(index, 0, alarm);
      changeAlarm(alarm, "Wecker wiederhergestellt");
    });
  };
  $("confirmDelete").showModal();
}

function skipNext(alarm) {
  if (alarm.skip > Date.now()) {
    delete alarm.skip;
    changeAlarm(alarm, "Überspringen aufgehoben");
    return;
  }
  const next = nextWake(alarm, new Date());
  if (!next) return;
  alarm.skip = next.getTime();
  changeAlarm(alarm, `${alarm.time} einmal übersprungen`, () => {
    delete alarm.skip;
    changeAlarm(alarm, "Überspringen aufgehoben");
  });
}

function sample(scene) {
  return { name: scenes[scene].name, time: "07:30", scene, duration: 30 };
}

document.addEventListener("click", event => {
  const button = event.target.closest("button");
  if (!button) return;
  if (button.hasAttribute("data-close")) {
    const dialog = button.closest("dialog");
    if (dialog === $("editor") && !$("timePicker").hidden) return cancelTime();
    return dialog.close();
  }
  const { action, view } = button.dataset;
  if (view) return switchView(view);
  if (!action) return;
  const id = Number(button.closest("[data-id]")?.dataset.id);
  const alarm = state.alarms.find(a => a.id === id);
  const scene = button.closest("[data-scene]")?.dataset.scene;
  if ($("options").open) $("options").close();
  switch (action) {
    case "toggle":
      if (alarm.date && new Date(`${alarm.date}T${alarm.time}`) <= new Date()) {
        editAlarm(alarm, { reactivate: true });
        break;
      }
      alarm.enabled = !alarm.enabled;
      delete alarm.skip;
      record(alarm.enabled ? "Wecker aktiviert" : "Wecker deaktiviert", alarm);
      renderAlarms();
      document.querySelector(`.alarm-row[data-id="${id}"] .switch`).focus({preventScroll: true});
      break;
    case "skip": skipNext(alarm); break;
    case "delete": confirmDelete(alarm); break;
    case "options": showOptions(alarm); break;
    case "new": editAlarm(null, { scene }); break;
    case "time":
    case "light":
    case "edit": editAlarm(alarm, { shortcut: action }); break;
    case "preview": preview(alarm || sample(scene)); break;
  }
});

$("sceneList").innerHTML = Object.entries(scenes).map(([id, scene]) =>
  `<article class="scene-card" data-scene="${id}">${art(id)}
    <div><h3>${scene.name}</h3><p>Schlafzimmer${dot}${scene.brightness} %</p></div>
    <div class="scene-actions">${previewButton}
      <button class="glass icon" data-action="new" aria-label="Wecker mit ${scene.name} erstellen" title="Wecker erstellen">${icon("plus")}</button>
    </div>
  </article>`
).join("");

applyTheme();
renderAlarms();
renderHistory();
let lastMinute = Math.floor(Date.now() / 60000);
setInterval(() => {
  const minute = Math.floor(Date.now() / 60000);
  if (minute === lastMinute) return;
  lastMinute = minute;
  const next = nextAlarm(new Date());
  const expired = state.alarms.some(a => a.skip <= Date.now() || (a.date && a.enabled && !nextWake(a, new Date())));
  if (!expired && next && String(next.alarm.id) === $("hero").dataset.id && $("countdown")) {
    $("countdown").innerHTML = until(next.wake, new Date());
  } else {
    renderAlarms();
  }
}, 1000);

let editedAlarm;
let shouldEnable;
let fixedDate;
$("days").innerHTML = weekdays.map(day =>
  `<button type="button" aria-pressed="false">${day}</button>`).join("");
const dayButtons = [...$("days").children];
const chosenDays = () => dayButtons.flatMap((button, day) => button.ariaPressed === "true" ? [day] : []);

$("sceneOptions").innerHTML = Object.entries(scenes).map(([id, scene]) =>
  `<label><input type="radio" name="scene" value="${id}">${art(id, "swatch")}${scene.name}</label>`
).join("");
$("editorArt").innerHTML = Object.keys(scenes).map(scene => art(scene)).join("");

let wakeTime;
let clock;
const dial = $("dial");
const dialSize = 320;
const center = dialSize / 2;
const innerRadius = 78;
const outerRadius = 125;
const reducedMotion = matchMedia("(prefers-reduced-motion: reduce)");

function point(step, radius) {
  const angle = step * Math.PI / 30;
  return [center + Math.sin(angle) * radius, center - Math.cos(angle) * radius];
}

$("ticks").innerHTML = Array.from({ length: 60 }, (_, i) =>
  `<path transform="rotate(${6 * i} 160 160)" d="M160 6v${i % 5 ? 3 : 7}" class="${i % 5 ? "" : "major"}"/>`
).join("");

function paintHand(step, radius) {
  clock.hand = { step, radius };
  const [x, y] = point(step, radius);
  $("hand").setAttribute("x2", x);
  $("hand").setAttribute("y2", y);
  $("tip").setAttribute("cx", x);
  $("tip").setAttribute("cy", y);
  $("picked").setAttribute("x", x);
  $("picked").setAttribute("y", y);
}

function glideTo(step, radius, switching) {
  cancelAnimationFrame(clock.frame);
  clock.frame = null;
  const from = clock.hand;
  if (!from || reducedMotion.matches) return paintHand(step, radius);

  // One revolution is 60 steps. Cross midnight along the shorter arc.
  const turn = ((step - from.step) % 60 + 90) % 60 - 30;
  const reach = radius - from.radius;
  if (Math.abs(turn) < .12 && Math.abs(reach) < 1) return paintHand(step, radius);
  const start = performance.now();
  const duration = switching ? 340 : 130 + Math.abs(turn) * 2;
  function frame(now) {
    const t = Math.max(0, Math.min(1, (now - start) / duration));
    const ease = switching ? t * t * (3 - 2 * t) : 1 - (1 - t) ** 3;
    paintHand(from.step + turn * ease, from.radius + reach * ease);
    if (t < 1) {
      clock.frame = requestAnimationFrame(frame);
    } else {
      clock.frame = null;
      paintHand(step, radius);
      if (clock.advance) pickUnit("minute");
    }
  }
  clock.frame = requestAnimationFrame(frame);
}

function positionHand(switching = false) {
  const hours = clock.unit === "hour";
  const value = clock[clock.unit];
  const inner = hours && (value === 0 || value > 12);
  const step = hours ? (value % 12) * 5 : value;
  $("picked").textContent = hours && value ? value : pad(value);
  for (const label of $("numbers").children) {
    const distance = Math.abs(step - Number(label.dataset.step));
    const covered = !hours && step % 5 && Math.min(distance, 60 - distance) < 3;
    label.style.visibility = covered ? "hidden" : "";
  }
  glideTo(step, inner ? innerRadius : outerRadius, switching);
  $("hour").textContent = pad(clock.hour);
  $("minute").textContent = pad(clock.minute);
  dial.setAttribute("aria-valuenow", value);
  updateLightStart(clock.hour * 60 + clock.minute);
}

function pickUnit(unit) {
  const switching = clock.unit && clock.unit !== unit;
  clock.advance = false;
  clock.unit = unit;
  const hours = unit === "hour";
  const name = hours ? "Stunde" : "Minute";
  $("editorTitle").textContent = `${name} wählen`;
  $("hour").ariaPressed = hours;
  $("minute").ariaPressed = !hours;
  $("acceptTime").textContent = hours ? "Weiter" : clock.quick ? "Speichern" : "Übernehmen";
  $("earlier").setAttribute("aria-label", `Eine ${name} früher`);
  $("later").setAttribute("aria-label", `Eine ${name} später`);
  dial.setAttribute("aria-label", name);
  dial.setAttribute("aria-valuemax", hours ? 23 : 59);
  $("numbers").innerHTML = Array.from({ length: hours ? 24 : 12 }, (_, i) => {
    const step = (i % 12) * 5;
    const inner = i >= 12;
    const [x, y] = point(step, inner ? innerRadius : outerRadius);
    const label = hours ? (i === 12 ? "00" : i || 12) : pad(step);
    return `<text x="${x}" y="${y}" class="${inner ? "inner" : ""}" data-step="${step}">${label}</text>`;
  }).join("");
  if (switching && !reducedMotion.matches) {
    const echo = $("tip").cloneNode();
    echo.removeAttribute("id");
    $("tip").before(echo);
    echo.animate([
      { opacity: .48, transform: "scale(1)" },
      { opacity: 0, transform: "scale(1.55)" },
    ], { duration: 300, easing: "ease-out" }).onfinish = () => echo.remove();
    $("numbers").animate([
      { opacity: 0, transform: hours ? "scale(1.09)" : "scale(.91)" },
      { opacity: 1, transform: "scale(1)" },
    ], { duration: 280, easing: "cubic-bezier(.2,.8,.25,1)" });
    $("picked").animate([{ opacity: 0 }, { opacity: 1 }], 240);
  }
  positionHand(switching);
}

function showPicker(open) {
  cancelAnimationFrame(clock?.frame);
  $("alarmDetails").hidden = $("alarmActions").hidden = $("openTime").hidden = open;
  $("timePicker").hidden = $("timeParts").hidden = $("timeActions").hidden = !open;
  $("remove").hidden = open || !editedAlarm;
  $("editorScroll").scrollTop = 0;
  if (!open) {
    $("editorTitle").textContent = editedAlarm ? "Wecker bearbeiten" : "Neuer Wecker";
    $("wakeTime").textContent = wakeTime;
    $("openTime").setAttribute("aria-label", `Weckzeit ändern, ${wakeTime} Uhr`);
    refreshStart();
  }
}

function chooseTime(initial) {
  const [hour, minute] = wakeTime.split(":").map(Number);
  const quick = Boolean(initial && editedAlarm);
  clock = { hour, minute, initial, quick };
  $("showDetails").hidden = !quick;
  $("cancelTime").hidden = quick;
  showCalendar(false);
  showPicker(true);
  pickUnit("hour");
  dial.focus({ preventScroll: true });
}

function applyTime() {
  wakeTime = timeAt(clock.hour * 60 + clock.minute);
  showPicker(false);
  $("openTime").focus({ preventScroll: true });
}

function acceptTime() {
  if (clock.unit === "hour") {
    pickUnit("minute");
    dial.focus({ preventScroll: true });
    return;
  }
  applyTime();
  if (clock.quick) $("alarmForm").requestSubmit();
}

function cancelTime() {
  if (clock.initial) return $("editor").close();
  showPicker(false);
  $("openTime").focus({ preventScroll: true });
}

function shiftTime(delta) {
  if (clock.advance) pickUnit("minute");
  const limit = clock.unit === "hour" ? 24 : 60;
  clock[clock.unit] = (clock[clock.unit] + delta + limit) % limit;
  positionHand();
}

function moveHand(event) {
  const box = dial.getBoundingClientRect();
  const x = (event.clientX - box.left) * dialSize / box.width - center;
  const y = (event.clientY - box.top) * dialSize / box.height - center;
  const radius = Math.hypot(x, y);
  if (radius < 36) return;
  const previous = clock[clock.unit];
  const step = Math.atan2(x, -y) * 30 / Math.PI;
  if (clock.unit === "hour") {
    const hour = (Math.round(step / 5) + 12) % 12;
    const inner = radius < (innerRadius + outerRadius) / 2;
    clock.hour = inner ? (hour ? hour + 12 : 0) : hour || 12;
  } else {
    const nearest = Math.round(step / 5) * 5;
    const [nx, ny] = point(nearest, outerRadius);
    const onLabel = !clock.dragged && Math.hypot(x + center - nx, y + center - ny) < 22;
    clock.minute = ((onLabel ? nearest : Math.round(step)) + 60) % 60;
  }
  if (clock[clock.unit] !== previous) positionHand();
  if (clock.dragged) {
    cancelAnimationFrame(clock.frame);
    clock.frame = null;
    const reach = clock.unit === "hour" ? Math.max(innerRadius, Math.min(outerRadius, radius)) : outerRadius;
    paintHand((step + 60) % 60, reach);
  }
  return true;
}

dial.onpointerdown = event => {
  if (!event.isPrimary || event.button !== 0 || clock.pointer !== undefined) return;
  if (clock.advance) pickUnit("minute");
  clock.dragged = false;
  clock.origin = [event.clientX, event.clientY];
  clock.before = clock[clock.unit];
  if (!moveHand(event)) return;
  clock.pointer = event.pointerId;
  dial.setPointerCapture(event.pointerId);
};
dial.onpointermove = event => {
  if (clock.pointer !== event.pointerId) return;
  const [x, y] = clock.origin;
  if (Math.hypot(event.clientX - x, event.clientY - y) > 5) clock.dragged = true;
  moveHand(event);
};
dial.onpointerup = event => {
  if (clock.pointer !== event.pointerId) return;
  moveHand(event);
  delete clock.pointer;
  dial.releasePointerCapture(event.pointerId);
  if (clock.dragged) positionHand();
  if (clock.unit === "hour") {
    if (clock.frame) clock.advance = true;
    else pickUnit("minute");
  }
};
dial.onlostpointercapture = event => {
  if (clock.pointer !== event.pointerId) return;
  delete clock.pointer;
  clock[clock.unit] = clock.before;
  positionHand();
};
dial.onkeydown = event => {
  if (clock.advance) pickUnit("minute");
  const limit = clock.unit === "hour" ? 23 : 59;
  const delta = {
    ArrowUp: 1, ArrowRight: 1, ArrowDown: -1, ArrowLeft: -1,
    Home: -clock[clock.unit], End: limit - clock[clock.unit],
  }[event.key];
  if (delta !== undefined) shiftTime(delta);
  else if (event.key === "Enter" || event.key === " ") acceptTime();
  else return;
  event.preventDefault();
};
$("earlier").onclick = () => shiftTime(-1);
$("later").onclick = () => shiftTime(1);
$("hour").onclick = () => pickUnit("hour");
$("minute").onclick = () => pickUnit("minute");
$("openTime").onclick = () => chooseTime(false);
$("acceptTime").onclick = acceptTime;
$("showDetails").onclick = applyTime;
$("cancelTime").onclick = cancelTime;
$("editor").onclose = () => cancelAnimationFrame(clock?.frame);

function dateLabel(value) {
  if (!value) return "Datum auswählen";
  const date = new Date(value + "T12:00");
  const today = new Date();
  const tomorrow = new Date(today);
  tomorrow.setDate(today.getDate() + 1);
  let day = date.toLocaleDateString("de-DE", { weekday: "short" });
  if (value === localDate(today)) day = "Heute";
  if (value === localDate(tomorrow)) day = "Morgen";
  const format = { day: "numeric", month: "long" };
  if (date.getFullYear() !== today.getFullYear()) format.year = "numeric";
  return `${day}, ${date.toLocaleDateString("de-DE", format)}`;
}

let month;
function renderCalendar() {
  const now = new Date();
  const first = (month.getDay() + 6) % 7;
  const count = new Date(month.getFullYear(), month.getMonth() + 1, 0).getDate();
  $("month").textContent = month.toLocaleDateString("de-DE", { month: "long", year: "numeric" });
  $("prevMonth").disabled = month <= now;
  const cells = weekdays.map(day => `<span>${day}</span>`);
  for (let day = 1; day <= count; day++) {
    const date = new Date(month);
    date.setDate(day);
    const key = localDate(date);
    const past = new Date(`${key}T${wakeTime}`) <= now;
    const offset = day === 1 ? `style="grid-column:${first + 1}"` : "";
    cells.push(`<button type="button" data-date="${key}" aria-label="${dateLabel(key)}"
      aria-pressed="${key === $("once").value}" ${past ? "disabled" : ""} ${offset}>${day}</button>`);
  }
  $("dates").innerHTML = cells.join("");
}

function showCalendar(open) {
  $("dateField").setAttribute("aria-expanded", open);
  $("calendarGrid").hidden = !open;
  if (!open) return;
  month = new Date($("once").value + "T00:00");
  if (month < new Date()) month = new Date();
  month.setDate(1);
  renderCalendar();
  $("calendarGrid").scrollIntoView({ block: "nearest" });
}

$("dateField").onclick = () => showCalendar($("calendarGrid").hidden);
$("prevMonth").onclick = () => { month.setMonth(month.getMonth() - 1); renderCalendar(); };
$("nextMonth").onclick = () => { month.setMonth(month.getMonth() + 1); renderCalendar(); };
$("dates").onclick = event => {
  const value = event.target.dataset.date;
  if (!value) return;
  fixedDate = true;
  $("once").value = value;
  showCalendar(false);
  refreshStart();
  $("dateField").focus();
};
$("editor").oncancel = event => {
  if (!$("timePicker").hidden) {
    event.preventDefault();
    cancelTime();
    return;
  }
  if ($("calendarGrid").hidden) return;
  event.preventDefault();
  showCalendar(false);
  $("dateField").focus();
};

function updateLightStart(time) {
  const start = time - Number($("duration").value);
  const scene = scenes[$("alarmForm").elements.scene.value];
  $("fadeStart").textContent = `Licht ab ${timeAt(start)} Uhr${start < 0 ? " am Vortag" : ""} · ${scene.brightness} %`;
}

const durationSlider = $("duration");
const durationPosition = value => `${100 * (value - durationSlider.min) / (durationSlider.max - durationSlider.min)}%`;
$("durationMarks").innerHTML = [5, 15, 30, 45, 60].map(value =>
  `<button type="button" value="${value}" style="--position:${durationPosition(value)}" aria-label="${value} Minuten" tabindex="-1">${value}</button>`
).join("");

function updateDuration() {
  const { value, parentElement } = durationSlider;
  $("durationValue").value = `${value} Min.`;
  durationSlider.setAttribute("aria-valuetext", `${value} Minuten`);
  parentElement.style.setProperty("--progress", durationPosition(value));
  parentElement.style.setProperty("--turn", `${(value - 30) * 3}deg`);
  for (const mark of $("durationMarks").children) mark.ariaPressed = mark.value === value;
  const scene = $("alarmForm").elements.scene.value;
  $("lightSummary").textContent = `${scenes[scene].name} · ${value} Min.`;
  updateLightStart(minutes(wakeTime));
}

$("durationMarks").onclick = event => {
  const mark = event.target.closest("button");
  if (!mark) return;
  durationSlider.value = mark.value;
  updateDuration();
};
durationSlider.oninput = updateDuration;

function refreshStart() {
  const sceneId = $("alarmForm").elements.scene.value;
  Object.keys(scenes).forEach((id, i) => {
    $("editorArt").children[i].classList.toggle("current", id === sceneId);
  });
  $("dateError").hidden = true;
  updateDuration();
  if (!fixedDate) {
    const now = new Date();
    const next = new Date(`${localDate(now)}T${wakeTime}`);
    if (next <= now) next.setDate(next.getDate() + 1);
    $("once").value = localDate(next);
  }
  updateScheduleSummary();
  if (!$("calendarGrid").hidden) renderCalendar();
}

function updateScheduleSummary() {
  const days = chosenDays();
  const date = dateLabel($("once").value);
  $("dateText").textContent = date;
  $("scheduleSummary").textContent = $("once").disabled
    ? (days.length ? repeatText({ days }) : "Tage auswählen")
    : date;
}

function changeMode() {
  showCalendar(false);
  $("dateError").hidden = true;
  const weekly = $("alarmForm").elements.mode.value === "weekly";
  $("days").hidden = !weekly;
  $("dateField").hidden = weekly;
  $("once").disabled = weekly;
  $("dayError").hidden = !weekly || chosenDays().length > 0;
  updateScheduleSummary();
}

$("schedulePanel").ontoggle = () => {
  if (!$("schedulePanel").open) showCalendar(false);
};
$("lightPanel").ontoggle = async () => {
  const panel = $("lightPanel");
  if (!panel.open) return;
  await Promise.allSettled(panel.getAnimations({ subtree: true }).map(animation => animation.finished));
  if (panel.open && $("editor").open) panel.scrollIntoView({ block: "nearest" });
};
$("days").onclick = event => {
  const button = event.target.closest("button");
  if (!button) return;
  button.ariaPressed = button.ariaPressed !== "true";
  changeMode();
};
$("frequency").onchange = changeMode;
$("sceneOptions").onchange = refreshStart;

function editAlarm(alarm, { scene = alarm?.scene || "dawn", reactivate = false, shortcut } = {}) {
  editedAlarm = alarm;
  shouldEnable = reactivate || !alarm || alarm.enabled;
  $("alarmName").value = alarm?.name || "";
  wakeTime = alarm?.time || "07:30";
  $("duration").value = alarm?.duration || 30;
  $("alarmForm").elements.scene.value = scene;
  $("schedulePanel").open = reactivate;
  $("lightPanel").open = shortcut === "light";
  fixedDate = Boolean(alarm?.date && !reactivate);
  if (fixedDate) $("once").value = alarm.date;
  $("alarmForm").elements.mode.value = alarm?.date ? "once" : "weekly";
  const days = alarm?.days.length ? alarm.days : [0,1,2,3,4];
  dayButtons.forEach((button, day) => { button.ariaPressed = days.includes(day); });
  changeMode();
  showPicker(false);
  $("editor").showModal();
  if (!alarm || shortcut === "time") chooseTime(true);
}

function draft() {
  const days = $("once").disabled ? chosenDays() : [];
  return {
    id: editedAlarm?.id || Date.now(),
    name: $("alarmName").value.trim() || "Wecker",
    time: wakeTime,
    scene: $("alarmForm").elements.scene.value,
    duration: Number($("duration").value),
    days, date: $("once").disabled ? null : $("once").value, enabled: shouldEnable,
  };
}

$("tryScene").onclick = () => preview(draft());
$("remove").onclick = () => confirmDelete(editedAlarm);
$("alarmForm").onsubmit = event => {
  event.preventDefault();
  if (!$("timePicker").hidden) return;
  const alarm = draft();
  if (!alarm.date && !alarm.days.length) {
    $("schedulePanel").open = true;
    dayButtons[0].focus();
    return;
  }
  if (alarm.date && new Date(`${alarm.date}T${alarm.time}`) <= new Date()) {
    $("schedulePanel").open = true;
    $("dateError").hidden = false;
    $("dateField").focus();
    return;
  }
  if (editedAlarm) {
    if (editedAlarm.time === alarm.time && editedAlarm.days.join() === alarm.days.join()) alarm.skip = editedAlarm.skip;
    state.alarms[state.alarms.indexOf(editedAlarm)] = alarm;
  } else {
    state.alarms.push(alarm);
  }
  $("editor").close();
  switchView("alarms");
  changeAlarm(alarm, editedAlarm ? "Wecker gespeichert" : "Wecker erstellt");
};

let animation;
function preview(alarm) {
  const scene = scenes[alarm.scene];
  let end = minutes(alarm.time);
  let length = alarm.duration;
  let seconds = state.speed;
  let position = 0;
  let running = false;
  let snoozing = false;
  let started;
  $("playerInfo").textContent = `Schlafzimmer · ${scene.name}`;
  $("lamps").style.filter = scene.filter;
  $("bedroom").style.setProperty("--light", scene.glow);
  $("player").showModal();
  record("Lichtvorschau gestartet", alarm);

  function paint() {
    const light = snoozing ? Math.max(0, 1 - (1-position)*length*2) : position;
    const value = snoozing && !light ? 0 : Math.round(1 + light * (scene.brightness - 1));
    const time = timeAt(end - length + length * position);
    $("lamps").style.opacity = (light ** .78) * scene.brightness / 100;
    $("bedroom").style.setProperty("--glow", (value / 100) ** .48);
    $("clock").textContent = time;
    $("percent").textContent = `${value} %`;
    $("seek").value = Math.round(position * 1000);
    $("seek").setAttribute("aria-valuetext", `${time} Uhr, ${value} Prozent`);
    $("seek").style.setProperty("--progress", `${position*100}%`);
  }

  function controls() {
    const done = position >= 1;
    const label = done ? "Erneut abspielen" : running ? "Pause" : "Fortsetzen";
    $("playPause").innerHTML = icon(done ? "history" : running ? "pause" : "play");
    $("playPause").setAttribute("aria-label", label);
    $("playPause").title = label;
    $("playerTitle").textContent = done ? "Guten Morgen!" : snoozing ? "Schlummern" : "Lichtvorschau";
    $("from").textContent = timeAt(end - length);
    $("to").textContent = timeAt(end);
    $("scale").textContent = `${length} Min. in ${seconds} Sek.`;
    $("snooze").textContent = `${state.snooze} Min. schlummern`;
    $("snooze").hidden = snoozing && !done;
  }

  function tick() {
    position = Math.min(1, (performance.now() - started) / (seconds * 1000));
    paint();
    if (position === 1) {
      running = false;
      controls();
    } else {
      animation = requestAnimationFrame(tick);
    }
  }

  function play() {
    started = performance.now() - position * seconds * 1000;
    running = true;
    controls();
    tick();
  }

  $("playPause").onclick = () => {
    if (running) {
      cancelAnimationFrame(animation);
      running = false;
      controls();
    } else {
      if (position === 1) {
        position = 0;
        length = alarm.duration;
        seconds = state.speed;
        end = minutes(alarm.time);
        snoozing = false;
      }
      play();
    }
  };
  $("snooze").onclick = () => {
    cancelAnimationFrame(animation);
    snoozing = true;
    end = Math.floor(end - length * (1-position)) + state.snooze;
    length = state.snooze;
    seconds = 5;
    position = 0;
    record(`${length} Min. geschlummert`, alarm);
    play();
  };
  $("seek").oninput = () => {
    cancelAnimationFrame(animation);
    running = false;
    position = Number($("seek").value) / 1000;
    paint();
    controls();
  };
  $("player").onclose = () => cancelAnimationFrame(animation);
  play();
}

for (const sheet of document.querySelectorAll("dialog:not(#confirmDelete)")) {
  const handle = document.createElement("div");
  handle.className = "sheet-handle";
  (sheet.querySelector(".time-field") || sheet).prepend(handle);
  let startY;
  handle.onpointerdown = event => {
    startY = event.clientY;
    handle.setPointerCapture(event.pointerId);
  };
  handle.onpointermove = event => {
    if (!handle.hasPointerCapture(event.pointerId)) return;
    sheet.style.translate = `0 ${Math.max(0, event.clientY - startY)}px`;
  };
  handle.onpointerup = event => {
    if (event.clientY - startY > 85) sheet.close();
    sheet.style.translate = "";
  };
  handle.onlostpointercapture = () => { sheet.style.translate = ""; };
}

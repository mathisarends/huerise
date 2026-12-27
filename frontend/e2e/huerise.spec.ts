import { createClient } from "@huerise/api";
import { expect, type Page, test } from "@playwright/test";

const client = createClient({
  baseUrl: "http://127.0.0.1:8418",
  headers: { Authorization: "Bearer demo" },
});
const api = client.huerise;
const button = (page: Page, name: string) => page.getByRole("button", { name, exact: true });

async function login(page: Page, url = "/") {
  await page.goto(url);
  await page.getByLabel("Huerise-Schlüssel").fill("demo");
  await button(page, "Verbinden").click();
  await expect(page.getByRole("heading", { name: "Meine Wecker" })).toBeVisible();
}

async function tapDial(page: Page, step: number, inner = false) {
  await page.locator("#dial").tap({ trial: true });
  const box = await page.locator("#dial").boundingBox();
  if (!box) throw new Error("Clock not visible");
  const radius = (inner ? 78 : 125) / 320;
  const angle = (step * Math.PI) / 30;
  await page.touchscreen.tap(
    box.x + box.width * (0.5 + radius * Math.sin(angle)),
    box.y + box.height * (0.5 - radius * Math.cos(angle)),
  );
}

async function addAlarm(name: string) {
  return api.createAlarm({
    body: {
      name,
      scene: "Schlafzimmer/Morgenrot",
      timezone: "Europe/Berlin",
      wakeTime: "06:10",
      weekdays: ["mon", "tue", "wed", "thu", "fri"],
      durationSeconds: 1,
      enabled: false,
    },
  });
}

test.beforeEach(async () => {
  for (const alarm of await api.listAlarms()) await api.deleteAlarm({ alarmId: alarm.id });
  for (const run of await api.listActiveRuns()) await api.cancelRun({ runId: run.id });
});
test.afterAll(async () => {
  await client.close();
});

test("serves the SDK locally and proxies versioned requests during development", async ({
  page,
}) => {
  await login(page, "http://127.0.0.1:5188");
  await button(page, "Lichtszenen").click();
  await expect(page.getByRole("heading", { name: "Lavendel" })).toBeVisible();
});

test("uses a tab-scoped key and remembers preferences after disconnect", async ({ page }) => {
  await page.goto("/");
  await page.getByLabel("Huerise-Schlüssel").fill("wrong");
  await button(page, "Verbinden").click();
  await expect(page.getByRole("alert")).toContainText("nicht akzeptiert");
  await login(page);
  await expect(page.getByText("Kein aktiver Wecker")).toBeVisible();
  await button(page, "Hellen Modus einschalten").click();
  await page.reload();
  await expect(button(page, "Dunklen Modus einschalten")).toBeVisible();
  expect(await page.evaluate(() => JSON.stringify(localStorage))).not.toContain("demo");
  await button(page, "Einstellungen").click();
  await button(page, "Verbindung trennen").click();
  await page.reload();
  await expect(button(page, "Verbinden")).toBeVisible();
  expect(await page.evaluate(() => sessionStorage.length)).toBe(0);
});

test("creates a weekly alarm on the touch dial, skips and undoes, then edits and deletes", async ({
  page,
}) => {
  await login(page);
  await button(page, "Neuer Wecker").tap();
  await tapDial(page, 40);
  await expect(page.getByRole("slider", { name: "Minute" })).toBeVisible();
  await tapDial(page, 25);
  await button(page, "Übernehmen").tap();
  await expect(page.locator("#alarmName")).toBeVisible();
  await expect(page.locator("details[open]")).toHaveCount(0);
  await page.locator("#alarmName").fill("Frühsport");
  await page.locator("#lightPanel summary").tap();
  await page.getByText("Lavendel", { exact: true }).tap();
  await button(page, "15 Minuten").tap();
  await page.locator("#schedulePanel summary").tap();
  await expect(page.locator("#lightPanel")).not.toHaveAttribute("open");
  const today = new Intl.DateTimeFormat("en-US", {
    weekday: "short",
    timeZone: "Europe/Berlin",
  }).format(new Date());
  const avoidToday = ["Tue", "Thu"].includes(today);
  const selected = avoidToday ? ["mon", "wed"] : ["tue", "thu"];
  for (const day of avoidToday ? ["Di", "Do", "Fr"] : ["Mo", "Mi", "Fr"])
    await button(page, day).tap();
  await button(page, "Speichern").tap();
  await expect(page.locator(".alarm-row")).toHaveCount(1);
  const [created] = await api.listAlarms();
  expect(created).toMatchObject({
    name: "Frühsport",
    wakeTime: "08:25:00",
    durationSeconds: 900,
    weekdays: selected,
    scene: "00000000-0000-0000-0000-000000000003",
  });
  await button(page, "Überspringen").tap();
  await expect(button(page, "Rückgängig")).toBeVisible();
  await page.reload();
  await button(page, "Zurücknehmen").tap();
  await expect(button(page, "Überspringen")).toBeVisible();
  expect((await api.listAlarms())[0]?.nextWakeAt).toBe(created?.nextWakeAt);
  await button(page, "Uhrzeit 08:25 ändern").tap();
  await tapDial(page, 35, true);
  await expect(page.getByRole("slider", { name: "Minute" })).toBeVisible();
  await tapDial(page, 55);
  await button(page, "Eine Minute später").tap();
  await button(page, "Speichern").tap();
  await expect(button(page, "Uhrzeit 19:56 ändern")).toBeVisible();
  await page.getByRole("switch", { name: "Wecker um 19:56" }).tap();
  await expect(page.getByRole("switch", { name: "Wecker um 19:56" })).toHaveAttribute(
    "aria-checked",
    "false",
  );
  await page.reload();
  await button(page, "Optionen für 19:56").tap();
  await button(page, "Wecker löschen").tap();
  await button(page, "Abbrechen").tap();
  await expect(page.locator(".alarm-row")).toHaveCount(1);
  await page.locator(".alarm-row .details").first().tap();
  await button(page, "Wecker löschen").tap();
  await button(page, "Löschen").tap();
  await expect(page.locator(".alarm-row")).toHaveCount(0);
  expect(await api.listAlarms()).toEqual([]);
  await button(page, "Neu anlegen").tap();
  await expect(page.locator("#alarmName")).toHaveValue("Frühsport");
  await button(page, "Speichern").tap();
  await expect(page.locator(".alarm-row")).toHaveCount(1);
  expect((await api.listAlarms())[0]).toMatchObject({
    enabled: false,
    weekdays: selected,
    wakeTime: "19:56:00",
  });
});

test("uses the German one-off calendar and reopens the saved date", async ({ page }) => {
  await addAlarm("Reise");
  await login(page);
  await page.locator(".alarm-info > .details").click();
  await page.locator("#schedulePanel summary").click();
  await page.getByText("Einmalig", { exact: true }).click();
  await page.locator("#dateField").click();
  await button(page, "Nächster Monat").click();
  await page.locator("#dates button").filter({ hasText: /^14$/ }).click();
  const date = await page.locator("#dateField").textContent();
  await button(page, "Speichern").click();
  await expect(page.getByText("Wecker gespeichert")).toBeVisible();
  const [alarm] = await api.listAlarms();
  expect(alarm?.onDate).toMatch(/-14$/);
  expect(alarm?.weekdays).toEqual([]);
  expect(alarm?.durationSeconds).toBe(1);
  await page.reload();
  await page.locator(".alarm-info > .details").click();
  await page.locator("#schedulePanel summary").click();
  expect(await page.locator("#dateField").textContent()).toBe(date);
  await page.getByText("Wöchentlich", { exact: true }).click();
  await button(page, "Speichern").click();
  await expect(page.getByText("Wecker gespeichert")).toBeVisible();
  expect((await api.listAlarms())[0]?.onDate).toBeNull();
});

test("distinguishes the same scene name across rooms and saves the chosen UUID", async ({
  page,
}) => {
  const scenes = await api.listScenes();
  const secondRoom = scenes[2];
  if (!secondRoom) throw new Error("Missing test scene");
  await page.route("**/api/v1/scenes", (route) =>
    route.fulfill({
      json: scenes.map((scene) =>
        scene.id === secondRoom.id ? { ...scene, group: "Gästezimmer", name: "Morgenrot" } : scene,
      ),
    }),
  );
  await login(page);
  await button(page, "Neuer Wecker").click();
  await button(page, "Weiter").click();
  await button(page, "Übernehmen").click();
  await expect(page.locator("#lightPanel summary")).toContainText("Szene wählen");
  await expect(button(page, "Vorschau")).toBeDisabled();
  await page.locator("#lightPanel summary").click();
  await button(page, "Alle Szenen und Profile").click();
  await page.getByLabel("Szene oder Raum suchen").fill("Gäste");
  await expect(page.locator(".picker-list button")).toHaveCount(1);
  await page.locator(".picker-list button").click();
  await page.locator("#lightPanel summary").click();
  await expect(page.locator("#lightPanel summary")).toContainText("Morgenrot · Gästezimmer");
  await button(page, "Speichern").click();
  await expect(page.locator(".alarm-row")).toHaveCount(1);
  expect((await api.listAlarms())[0]?.scene).toEqual(secondRoom.id);
});

test("previews locally and controls only confirmed live runs", async ({ page }) => {
  const writes: string[] = [];
  page.on("request", (request) => {
    if (request.url().includes("/api/") && request.method() !== "GET") writes.push(request.url());
  });
  await login(page);
  await button(page, "Einstellungen").click();
  await page.getByText("9 Min.", { exact: true }).click();
  await button(page, "Schließen").click();
  await button(page, "Lichtszenen").click();
  await button(page, "Vorschau").first().click();
  await button(page, "Pause").click();
  await page.locator("#seek").press("End");
  await expect(page.getByText("Guten Morgen!")).toBeVisible();
  await button(page, "9 Min. schlummern").click();
  await expect(page.getByRole("heading", { name: "Schlummern" })).toBeVisible();
  await button(page, "Beenden").click();
  await button(page, "Morgenrot jetzt starten").click();
  await button(page, "Abbrechen").click();
  expect(writes).toEqual([]);
  await button(page, "Morgenrot jetzt starten").click();
  await button(page, "Licht starten").click();
  await button(page, "9 Min. schlummern").click();
  await expect(button(page, "Schlummern beenden")).toBeVisible();
  const [snooze] = await api.listActiveRuns();
  expect(snooze?.parentId).toBeTruthy();
  expect(snooze?.durationSeconds).toBe(30);
  await button(page, "Schlummern beenden").click();
  await expect(button(page, "Schlummern beenden")).toHaveCount(0);
  expect(await api.listActiveRuns()).toEqual([]);
  await button(page, "Verlauf").click();
  await expect(page.locator(".event").filter({ hasText: "Geschlummert" }).first()).toBeVisible();
  expect(writes).toHaveLength(3);
});

test("a stale edit reports a conflict and leaves the server value alone", async ({ page }) => {
  const alarm = await addAlarm("Vorher");
  await login(page);
  await page.locator(".alarm-info > .details").click();
  await page.locator("#alarmName").fill("Lokaler Entwurf");
  await api.updateAlarm({ alarmId: alarm.id, body: { name: "Auf dem Handy" } });
  await button(page, "Speichern").click();
  await expect(page.getByRole("alert")).toContainText("inzwischen geändert");
  await expect(page.locator("#alarmName")).toHaveValue("Lokaler Entwurf");
  await button(page, "Schließen").click();
  await expect(page.locator(".alarm-row")).toContainText("Auf dem Handy");
});

test("missing bridge does not prevent scheduling by scene name", async ({ page }) => {
  await page.route("**/api/v1/scenes", (route) =>
    route.fulfill({
      status: 503,
      contentType: "application/problem+json",
      json: {
        code: "bridge_not_configured",
        status: 503,
        type: "urn:fastapi-canon:problem/bridge_not_configured",
        title: "Missing bridge",
      },
    }),
  );
  await login(page);
  await expect(page.getByRole("alert")).toContainText("Hue Bridge");
  await button(page, "Neuer Wecker").click();
  await button(page, "Weiter").click();
  await button(page, "Übernehmen").click();
  await button(page, "Speichern").click();
  await button(page, "Szene eingeben").click();
  await page.getByLabel("Szene oder ID").fill("Küche/Morgen");
  await button(page, "Übernehmen").click();
  await button(page, "Speichern").click();
  await expect(page.locator(".alarm-row")).toHaveCount(1);
  expect((await api.listAlarms())[0]?.scene).toBe("Küche/Morgen");
});

test("keeps precise durations when switching controls and saves the nested dial only on submit", async ({
  page,
}) => {
  await page.setViewportSize({ width: 1366, height: 850 });
  await page.emulateMedia({ reducedMotion: "reduce" });
  const seed = await addAlarm("Sonnenlicht");
  await api.updateAlarm({ alarmId: seed.id, body: { durationSeconds: 95 } });
  await login(page);
  await page.locator(".alarm-info > .details").click();
  await expect(button(page, "Schließen")).toBeFocused();
  await page.locator("#lightPanel summary").click();
  await expect(page.getByRole("spinbutton", { name: "Sek." })).toHaveValue("35");
  await button(page, "Zum Regler").click();
  await expect(button(page, "Lichtdauer genau einstellen")).toContainText("1 Min. 35 Sek.");
  await button(page, "Weckzeit ändern, 06:10 Uhr").click();
  const dial = page.locator("#dial");
  await expect(dial).toBeFocused();
  await dial.press("Home");
  await dial.press("Enter");
  await dial.press("End");
  await dial.press("Escape");
  await expect(button(page, "Weckzeit ändern, 06:10 Uhr")).toBeVisible();
  await button(page, "Weckzeit ändern, 06:10 Uhr").click();
  await dial.press("ArrowRight");
  await dial.press("Enter");
  await dial.press("ArrowDown");
  await dial.press("Enter");
  await expect(button(page, "Weckzeit ändern, 07:09 Uhr")).toBeVisible();
  expect((await api.listAlarms())[0]?.wakeTime).toBe("06:10:00");
  await button(page, "Speichern").click();
  await expect(button(page, "Uhrzeit 07:09 ändern")).toBeVisible();
  expect((await api.listAlarms())[0]?.durationSeconds).toBe(95);
});

test("fits the compact dialog, touch dial and calendar in portrait and landscape", async ({
  page,
}) => {
  await addAlarm("Ein langer Weckername für einen besonders schmalen Bildschirm");
  await page.setViewportSize({ width: 320, height: 568 });
  await login(page);
  const checkWidth = async () => {
    const overflow = await page.evaluate(() =>
      [document.documentElement, ...document.querySelectorAll("dialog[open], #editorScroll")]
        .filter((element) => element.scrollWidth > element.clientWidth + 1)
        .map((element) => element.id || element.tagName),
    );
    expect(overflow).toEqual([]);
  };
  await checkWidth();
  await expect(page.getByRole("navigation")).toBeInViewport({ ratio: 0.99 });
  await button(page, "Uhrzeit 06:10 ändern").click();
  await expect(page.locator("#dial")).toBeInViewport({ ratio: 0.99 });
  await checkWidth();
  await page.setViewportSize({ width: 568, height: 320 });
  await expect(page.locator("#dial")).toBeInViewport({ ratio: 0.99 });
  await expect(button(page, "Weiter")).toBeInViewport({ ratio: 0.99 });
  await checkWidth();
  await button(page, "Details").click();
  await page.setViewportSize({ width: 320, height: 568 });
  await page.locator("#schedulePanel summary").click();
  await page.getByText("Einmalig", { exact: true }).click();
  await page.locator("#dateField").click();
  await expect(button(page, "Speichern")).toBeInViewport({ ratio: 0.99 });
  await checkWidth();
  await button(page, "Schließen").click();
  await page.keyboard.press("Escape");
  await button(page, "Einstellungen").click();
  await checkWidth();
});

test("clears an expired key, then supports a login without browser storage", async ({ page }) => {
  await login(page);
  await button(page, "Einstellungen").click();
  await expect(button(page, "Verbindung prüfen")).toBeEnabled();
  await page.route("**/api/v1/status", (route) =>
    route.fulfill({ status: 401, json: { code: "authentication_required", status: 401 } }),
  );
  await button(page, "Verbindung prüfen").click();
  await expect(page.getByRole("alert")).toContainText("nicht mehr gültig");
  expect(await page.evaluate(() => sessionStorage.length)).toBe(0);
  await page.unroute("**/api/v1/status");
  await page.getByLabel("Huerise-Schlüssel").fill("demo");
  await page.getByRole("checkbox").uncheck();
  await button(page, "Verbinden").click();
  await expect(button(page, "Neuer Wecker")).toBeVisible();
  await page.reload();
  await expect(button(page, "Verbinden")).toBeVisible();
});

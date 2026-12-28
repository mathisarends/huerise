import { ApiError, createClient, type ProblemByCode, problemFrom } from "@huerise/api";
import type { HueriseClient } from "@huerise/api/huerise";
import { MutationCache, QueryClient, useQuery } from "@tanstack/react-query";
import { createContext, useContext, useMemo } from "react";
import { catalog } from "./scenes/catalog";

const messages: Record<keyof ProblemByCode, string> = {
  authentication_required:
    "Dieser Schlüssel wurde nicht akzeptiert. Prüfe deinen Huerise-Schlüssel.",
  alarm_changed:
    "Der Wecker wurde inzwischen geändert. Öffne ihn erneut, um den aktuellen Stand zu bearbeiten.",
  alarm_not_found: "Dieser Wecker wurde inzwischen gelöscht.",
  bridge_not_configured: "Die Hue Bridge ist noch nicht verbunden.",
  bridge_unavailable: "Die Hue Bridge ist gerade nicht erreichbar.",
  config_invalid:
    "Die Lichtprofile konnten nicht geladen werden. Prüfe die Konfiguration auf dem Server.",
  invalid_schedule: "Prüfe die Weckzeit, Zeitzone und das Datum oder die Wochentage.",
  invalid_sunrise: "Wähle eine Lichtszene und eine Dauer zwischen 1 Sekunde und 100 Minuten.",
  no_next_occurrence: "Es gibt keinen weiteren Termin für diesen Wecker.",
  no_skipped_occurrence: "Der übersprungene Termin lässt sich nicht mehr zurückholen.",
  profile_not_found: "Dieses Lichtprofil ist nicht mehr verfügbar. Wähle eine andere Szene.",
  run_changed: "Der Lichtverlauf hat sich geändert. Prüfe den aktuellen Stand.",
  run_inactive: "Dieser Lichtverlauf ist nicht mehr aktiv.",
  run_not_found: "Dieser Lichtverlauf ist nicht mehr verfügbar.",
  scene_ambiguous:
    "Mehrere Räume haben eine Szene mit diesem Namen. Wähle sie im passenden Raum aus.",
  scene_not_found: "Diese Szene fehlt oder schaltet keine Lampen ein.",
  stop_unconfirmed:
    "Stopp nicht bestätigt. Bitte prüfe die Lampen. Es wurde kein Schlummerwecker gestellt.",
  sunrise_interrupted:
    "Das Licht wurde zwischenzeitlich verändert. Der Aufhellvorgang wurde abgebrochen.",
  validation_error: "Prüfe deine Eingaben und versuche es noch einmal.",
  internal_error: "Auf dem Server ist ein Fehler aufgetreten. Versuche es gleich noch einmal.",
};

export function messageFor(error: unknown) {
  if (error instanceof ApiError && error.status === 401) return messages.authentication_required;
  const code = problemFrom(error)?.code;
  if (code && Object.hasOwn(messages, code)) return messages[code];
  return "Keine Verbindung zum Huerise-Server. Prüfe, ob er erreichbar ist.";
}

const storageKey = "huerise.tab";
export function savedKey() {
  try {
    return sessionStorage.getItem(storageKey);
  } catch {
    return null;
  }
}

export function saveKey(key: string | null) {
  try {
    if (key) sessionStorage.setItem(storageKey, key);
    else sessionStorage.removeItem(storageKey);
  } catch {
    // Browsers can disable storage for this tab.
  }
}

export function connect(key: string, expired: () => void) {
  const client = createClient({
    baseUrl: window.location.origin,
    headers: { Authorization: `Bearer ${key}` },
    timeoutMs: 15000,
    auth: {
      onCredentialsExpired() {
        expired();
        return false;
      },
    },
  });
  const queries = new QueryClient({
    defaultOptions: {
      queries: { retry: false, staleTime: 5000, networkMode: "always" },
      mutations: { retry: false, networkMode: "always" },
    },
    mutationCache: new MutationCache({
      onSettled: () => {
        void queries.invalidateQueries({ queryKey: ["schedule"] });
      },
    }),
  });
  return { client, queries };
}

export type Session = ReturnType<typeof connect>;
export const ApiContext = createContext<HueriseClient | null>(null);
export function useApi() {
  const api = useContext(ApiContext);
  if (!api) throw new Error("Missing session");
  return api;
}

export function useSchedules() {
  const api = useApi();
  const active = useQuery({
    queryKey: ["schedule", "active"],
    queryFn: ({ signal }) => api.listActiveRuns({ signal }),
    refetchInterval: (query) => (query.state.data?.length ? 2500 : 10000),
  });
  const alarms = useQuery({
    queryKey: ["schedule", "alarms"],
    queryFn: ({ signal }) => api.listAlarms({ signal }),
    refetchInterval: 15000,
  });
  return { alarms, active };
}

export function useCatalog() {
  const api = useApi();
  const scenes = useQuery({
    queryKey: ["scenes"],
    queryFn: ({ signal }) => api.listScenes({ signal }),
    staleTime: 60000,
    refetchInterval: (query) => (query.state.error ? 30000 : 180000),
  });
  const profiles = useQuery({
    queryKey: ["profiles"],
    queryFn: ({ signal }) => api.listProfiles({ signal }),
    staleTime: 60000,
  });
  const library = useMemo(
    () => catalog(scenes.data ?? [], profiles.data ?? []),
    [scenes.data, profiles.data],
  );
  return { library, scenes, profiles };
}

export function useStatus() {
  const api = useApi();
  return useQuery({
    queryKey: ["status"],
    queryFn: ({ signal }) => api.getStatus({ signal }),
    staleTime: 60000,
    refetchInterval: 120000,
  });
}

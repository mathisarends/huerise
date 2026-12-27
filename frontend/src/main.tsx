import { QueryClientProvider } from "@tanstack/react-query";
import { type FormEvent, useEffect, useState } from "react";
import { createRoot } from "react-dom/client";
import { ApiContext, connect, messageFor, type Session, savedKey, saveKey } from "./api";
import { ThemeButton, usePreferences } from "./components/Settings";
import { ArtImage, Brand, Feedback, IconButton } from "./components/ui";
import { Dashboard } from "./Dashboard";
import "./styles/layout.css";
import "./styles/dialogs.css";
import "./styles/application.css";

function App() {
  const prefs = usePreferences();
  const [expired, setExpired] = useState(false);
  const [session, setSession] = useState<Session | null>(() => {
    const token = savedKey();
    return token ? connect(token, expire) : null;
  });
  const [pending, setPending] = useState(false);
  const [issue, setIssue] = useState("");
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    if (!session) return;
    return () => {
      session.queries.clear();
      void session.client.close();
    };
  }, [session]);

  function expire() {
    disconnect();
    setExpired(true);
  }

  function disconnect() {
    saveKey(null);
    setSession(null);
    setVisible(false);
    setIssue("");
  }

  async function signIn(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    const values = new FormData(event.currentTarget);
    const key = String(values.get("key") ?? "").trim();
    setExpired(false);
    setIssue("");
    if (!/^[!-~]+$/.test(key)) {
      setIssue("Gib den Huerise-Schlüssel ohne Leerzeichen ein.");
      return;
    }
    setPending(true);
    const next = connect(key, expire);
    try {
      const alarms = await next.client.huerise.listAlarms();
      next.queries.setQueryData(["schedule", "alarms"], alarms);
      saveKey(values.has("remember") ? key : null);
      setExpired(false);
      setSession(next);
    } catch (error) {
      void next.client.close();
      setIssue(messageFor(error));
    } finally {
      setPending(false);
    }
  }

  if (!session)
    return (
      <div className="app welcome">
        <header className="topbar">
          <Brand />
          <ThemeButton prefs={prefs} />
        </header>
        <main>
          <article className="login">
            <div className="welcome-art">
              <ArtImage art="dawn" />
              <h1>Dein Lichtwecker</h1>
            </div>
            <form onSubmit={signIn}>
              <label htmlFor="key">Huerise-Schlüssel</label>
              <div className="secret-field">
                <input
                  id="key"
                  name="key"
                  required
                  type={visible ? "text" : "password"}
                  autoComplete="current-password"
                  autoCapitalize="off"
                  spellCheck={false}
                  aria-describedby="hint"
                  placeholder="API-Schlüssel eingeben"
                />
                <IconButton
                  label={visible ? "Schlüssel verbergen" : "Schlüssel anzeigen"}
                  icon="eye"
                  aria-pressed={visible}
                  onClick={() => setVisible(!visible)}
                />
              </div>
              <p className="note" id="hint">
                Du findest ihn als <code>HUERISE_API_KEY</code> in der <code>.env</code> deines
                Servers.
              </p>
              <label className="remember">
                <input type="checkbox" name="remember" defaultChecked /> In diesem Tab angemeldet
                bleiben
              </label>
              {(issue || expired) && (
                <Feedback>
                  {issue || "Dein Schlüssel ist nicht mehr gültig. Verbinde dich erneut."}
                </Feedback>
              )}
              <button type="submit" className="primary" disabled={pending}>
                {pending ? "Verbinde …" : "Verbinden"}
              </button>
            </form>
          </article>
        </main>
      </div>
    );

  return (
    <QueryClientProvider client={session.queries}>
      <ApiContext.Provider value={session.client.huerise}>
        <Dashboard prefs={prefs} disconnect={disconnect} />
      </ApiContext.Provider>
    </QueryClientProvider>
  );
}

const root = document.getElementById("root");
if (root) createRoot(root).render(<App />);

import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import { ApplicationForm } from "./components/ApplicationForm";
import { Board } from "./components/Board";
import { MatchPanel } from "./components/MatchPanel";
import { StatsPanel } from "./components/StatsPanel";
import type { Application, ApplicationInput, Stats, Status } from "./types";

type Tab = "board" | "stats" | "match";

// The tab lives in the URL hash, so a tab can be bookmarked or shared (#stats).
function tabFromHash(): Tab {
  const hash = window.location.hash.slice(1);
  return hash === "stats" || hash === "match" ? hash : "board";
}

const TABS: [Tab, string][] = [
  ["board", "Candidatures"],
  ["stats", "Statistiques"],
  ["match", "Analyse CV ↔ offre"],
];

export default function App() {
  const [tab, setTabState] = useState<Tab>(tabFromHash);
  const [applications, setApplications] = useState<Application[]>([]);
  const [stats, setStats] = useState<Stats | null>(null);
  const [offerToAnalyze, setOfferToAnalyze] = useState("");
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    try {
      const [list, numbers] = await Promise.all([api.list(), api.stats()]);
      setApplications(list);
      setStats(numbers);
      setError(null);
    } catch (err) {
      setError(`Impossible de joindre l'API : ${err instanceof Error ? err.message : err}`);
    }
  }, []);

  useEffect(() => {
    void refresh();
  }, [refresh]);

  useEffect(() => {
    const onHashChange = () => setTabState(tabFromHash());
    window.addEventListener("hashchange", onHashChange);
    return () => window.removeEventListener("hashchange", onHashChange);
  }, []);

  function setTab(next: Tab) {
    setTabState(next);
    window.history.replaceState(null, "", `#${next}`);
    if (next === "stats") void refresh();
  }

  async function create(data: ApplicationInput) {
    await api.create(data);
    await refresh();
  }

  async function move(id: number, status: Status) {
    // Optimistic update: the card moves at once, the server confirms after.
    setApplications((list) => list.map((a) => (a.id === id ? { ...a, status } : a)));
    try {
      await api.move(id, status);
    } finally {
      await refresh();
    }
  }

  async function remove(id: number) {
    if (!window.confirm("Supprimer cette candidature ?")) return;
    await api.remove(id);
    await refresh();
  }

  function analyze(application: Application) {
    setOfferToAnalyze(application.offer_text);
    setTab("match");
  }

  return (
    <div className="app">
      <header>
        <h1>Suivi de candidatures</h1>
        <nav>
          {TABS.map(([id, label]) => (
            <button
              key={id}
              type="button"
              className={tab === id ? "active" : ""}
              aria-current={tab === id ? "page" : undefined}
              onClick={() => setTab(id)}
            >
              {label}
            </button>
          ))}
        </nav>
      </header>
      <main>
        {error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
        {tab === "board" && (
          <>
            <Board
              applications={applications}
              onMove={move}
              onDelete={remove}
              onAnalyze={analyze}
            />
            <ApplicationForm onSubmit={create} />
          </>
        )}
        {tab === "stats" && <StatsPanel stats={stats} />}
        {tab === "match" && <MatchPanel initialOffer={offerToAnalyze} />}
      </main>
    </div>
  );
}

import { useEffect, useState, type FormEvent } from "react";
import { api, ApiError } from "../api";
import type { MatchResult } from "../types";

const CV_STORAGE_KEY = "tracker.cv";

interface MatchPanelProps {
  initialOffer?: string;
}

function scoreClass(score: number): string {
  if (score >= 75) return "good";
  return score >= 40 ? "medium" : "low";
}

function Chips({ title, items, kind }: { title: string; items: string[]; kind: string }) {
  if (items.length === 0) return null;
  return (
    <div className="chips">
      <h3>{title}</h3>
      <ul>
        {items.map((item) => (
          <li key={item} className={`chip chip-${kind}`}>
            {item}
          </li>
        ))}
      </ul>
    </div>
  );
}

export function MatchPanel({ initialOffer = "" }: MatchPanelProps) {
  const [cv, setCv] = useState(() => localStorage.getItem(CV_STORAGE_KEY) ?? "");
  const [offer, setOffer] = useState(initialOffer);
  const [result, setResult] = useState<MatchResult | null>(null);
  const [advice, setAdvice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => setOffer(initialOffer), [initialOffer]);
  useEffect(() => localStorage.setItem(CV_STORAGE_KEY, cv), [cv]);

  async function analyze(event: FormEvent) {
    event.preventDefault();
    setLoading(true);
    setError(null);
    setAdvice(null);
    try {
      setResult(await api.match(cv, offer));
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setLoading(false);
    }
  }

  async function askAdvice() {
    setLoading(true);
    setError(null);
    try {
      setAdvice((await api.advice(cv, offer)).advice);
    } catch (err) {
      setError(
        err instanceof ApiError && err.status === 503
          ? "Les conseils IA sont désactivés sur ce serveur (TRACKER_AI=claude pour les activer)."
          : err instanceof Error
            ? err.message
            : String(err),
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="match">
      <form className="panel" onSubmit={analyze}>
        <h2>Analyse CV ↔ offre</h2>
        <div className="row">
          <label>
            Ton CV (texte)
            <textarea required rows={10} value={cv} onChange={(e) => setCv(e.target.value)} />
          </label>
          <label>
            L'offre de stage
            <textarea
              required
              rows={10}
              value={offer}
              onChange={(e) => setOffer(e.target.value)}
            />
          </label>
        </div>
        <button type="submit" className="primary" disabled={loading}>
          Analyser
        </button>
      </form>

      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}

      {result && (
        <section className="panel result" aria-label="Résultat de l'analyse">
          <div className={`score score-${scoreClass(result.score)}`}>
            <span className="score-value">{result.score}</span>
            <span className="score-unit">/ 100</span>
          </div>
          <div className="meter" aria-hidden="true">
            <div style={{ width: `${result.score}%` }} />
          </div>
          <Chips title="Compétences trouvées" items={result.matched} kind="matched" />
          <Chips title="Compétences manquantes" items={result.missing} kind="missing" />
          <Chips title="Tes autres atouts" items={result.extra} kind="extra" />
          {result.suggestions.length > 0 && (
            <ul className="suggestions">
              {result.suggestions.map((tip) => (
                <li key={tip}>{tip}</li>
              ))}
            </ul>
          )}
          <button type="button" onClick={askAdvice} disabled={loading}>
            Conseils personnalisés (IA)
          </button>
          {advice && <p className="advice">{advice}</p>}
        </section>
      )}
    </div>
  );
}

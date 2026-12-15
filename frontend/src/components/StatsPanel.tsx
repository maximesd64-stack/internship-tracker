import { STATUSES, STATUS_LABELS, type Stats } from "../types";

const percent = (value: number) => `${Math.round(value * 100)} %`;

export function StatsPanel({ stats }: { stats: Stats | null }) {
  if (!stats) return <p>Chargement…</p>;
  const max = Math.max(1, ...Object.values(stats.by_status));
  const tiles = [
    ["Candidatures", String(stats.total)],
    ["Envoyées", String(stats.applied)],
    ["Taux de réponse", percent(stats.response_rate)],
    ["Taux d'entretien", percent(stats.interview_rate)],
    ["Offres", String(stats.offers)],
  ];
  return (
    <div className="stats">
      <div className="tiles">
        {tiles.map(([label, value]) => (
          <div key={label} className="tile">
            <span className="tile-value">{value}</span>
            <span className="tile-label">{label}</span>
          </div>
        ))}
      </div>
      <section className="panel" aria-label="Répartition par statut">
        <h2>Répartition par statut</h2>
        {STATUSES.map((status) => (
          <div key={status} className="bar-row">
            <span className="bar-label">{STATUS_LABELS[status]}</span>
            <div className="bar">
              <div
                className={`bar-fill column-${status}`}
                style={{ width: `${(stats.by_status[status] / max) * 100}%` }}
              />
            </div>
            <span className="bar-value">{stats.by_status[status]}</span>
          </div>
        ))}
      </section>
    </div>
  );
}

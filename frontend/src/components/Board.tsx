import { STATUSES, STATUS_LABELS, type Application, type Status } from "../types";

interface BoardProps {
  applications: Application[];
  onMove: (id: number, status: Status) => void;
  onDelete: (id: number) => void;
  onAnalyze: (application: Application) => void;
}

function formatDate(iso: string | null): string {
  return iso ? new Date(iso).toLocaleDateString("fr-FR") : "";
}

export function Board({ applications, onMove, onDelete, onAnalyze }: BoardProps) {
  return (
    <div className="board">
      {STATUSES.map((status) => {
        const column = applications.filter((a) => a.status === status);
        return (
          <section
            key={status}
            className={`column column-${status}`}
            aria-label={STATUS_LABELS[status]}
          >
            <h2>
              {STATUS_LABELS[status]} <span className="count">{column.length}</span>
            </h2>
            {column.length === 0 && <p className="empty">Aucune candidature</p>}
            {column.map((app) => (
              <article key={app.id} className="card">
                <h3>{app.company}</h3>
                <p className="position">{app.position}</p>
                <p className="meta">
                  {[app.location, app.applied_on && `envoyée le ${formatDate(app.applied_on)}`]
                    .filter(Boolean)
                    .join(" · ")}
                </p>
                <div className="card-actions">
                  <label>
                    <span className="sr-only">Statut de {app.company}</span>
                    <select
                      value={app.status}
                      onChange={(e) => onMove(app.id, e.target.value as Status)}
                    >
                      {STATUSES.map((s) => (
                        <option key={s} value={s}>
                          {STATUS_LABELS[s]}
                        </option>
                      ))}
                    </select>
                  </label>
                  {app.offer_text && (
                    <button type="button" onClick={() => onAnalyze(app)}>
                      Analyser
                    </button>
                  )}
                  <button
                    type="button"
                    className="danger"
                    aria-label={`Supprimer ${app.company}`}
                    onClick={() => onDelete(app.id)}
                  >
                    ✕
                  </button>
                </div>
              </article>
            ))}
          </section>
        );
      })}
    </div>
  );
}

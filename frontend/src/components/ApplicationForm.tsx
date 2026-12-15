import { useState, type FormEvent } from "react";
import { STATUSES, STATUS_LABELS, type ApplicationInput, type Status } from "../types";

interface FormProps {
  onSubmit: (data: ApplicationInput) => Promise<void>;
}

const EMPTY = { company: "", position: "", location: "", url: "", offer_text: "", notes: "" };

export function ApplicationForm({ onSubmit }: FormProps) {
  const [fields, setFields] = useState(EMPTY);
  const [status, setStatus] = useState<Status>("wishlist");
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const set = (name: keyof typeof EMPTY) => (value: string) =>
    setFields((current) => ({ ...current, [name]: value }));

  async function submit(event: FormEvent) {
    event.preventDefault();
    setSaving(true);
    setError(null);
    try {
      await onSubmit({
        company: fields.company.trim(),
        position: fields.position.trim(),
        location: fields.location.trim() || null,
        url: fields.url.trim() || null,
        offer_text: fields.offer_text,
        notes: fields.notes,
        status,
      });
      setFields(EMPTY);
      setStatus("wishlist");
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setSaving(false);
    }
  }

  return (
    <form className="panel form" onSubmit={submit}>
      <h2>Nouvelle candidature</h2>
      <div className="row">
        <label>
          Entreprise
          <input
            required
            value={fields.company}
            onChange={(e) => set("company")(e.target.value)}
          />
        </label>
        <label>
          Poste
          <input
            required
            value={fields.position}
            onChange={(e) => set("position")(e.target.value)}
          />
        </label>
      </div>
      <div className="row">
        <label>
          Ville
          <input value={fields.location} onChange={(e) => set("location")(e.target.value)} />
        </label>
        <label>
          Lien de l'offre
          <input
            type="url"
            placeholder="https://"
            value={fields.url}
            onChange={(e) => set("url")(e.target.value)}
          />
        </label>
        <label>
          Statut
          <select value={status} onChange={(e) => setStatus(e.target.value as Status)}>
            {STATUSES.map((s) => (
              <option key={s} value={s}>
                {STATUS_LABELS[s]}
              </option>
            ))}
          </select>
        </label>
      </div>
      <label>
        Texte de l'offre (pour l'analyse CV ↔ offre)
        <textarea
          rows={4}
          value={fields.offer_text}
          onChange={(e) => set("offer_text")(e.target.value)}
        />
      </label>
      <label>
        Notes
        <textarea rows={2} value={fields.notes} onChange={(e) => set("notes")(e.target.value)} />
      </label>
      {error && (
        <p className="error" role="alert">
          {error}
        </p>
      )}
      <button type="submit" className="primary" disabled={saving}>
        {saving ? "Enregistrement…" : "Ajouter"}
      </button>
    </form>
  );
}

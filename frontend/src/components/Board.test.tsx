import { render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it, vi } from "vitest";
import type { Application } from "../types";
import { Board } from "./Board";

const app = (id: number, company: string, status: Application["status"]): Application => ({
  id,
  company,
  position: "Stagiaire",
  url: null,
  status,
  location: "Paris",
  applied_on: status === "wishlist" ? null : "2026-12-01",
  offer_text: id === 1 ? "Python, SQL" : "",
  notes: "",
  created_at: "2026-12-01T10:00:00Z",
  updated_at: "2026-12-01T10:00:00Z",
});

const APPS = [app(1, "Nimbus", "applied"), app(2, "Orbitale", "interview"), app(3, "Pixel", "applied")];

function setup() {
  const handlers = { onMove: vi.fn(), onDelete: vi.fn(), onAnalyze: vi.fn() };
  render(<Board applications={APPS} {...handlers} />);
  return handlers;
}

describe("Board", () => {
  it("shows one column per status with its count", () => {
    setup();
    const applied = screen.getByRole("region", { name: "Envoyée" });
    expect(within(applied).getByText("Nimbus")).toBeInTheDocument();
    expect(within(applied).getByText("Pixel")).toBeInTheDocument();
    expect(within(applied).getByText("2")).toBeInTheDocument();
    const offers = screen.getByRole("region", { name: "Offre" });
    expect(within(offers).getByText("Aucune candidature")).toBeInTheDocument();
  });

  it("moves a card when its status changes", async () => {
    const { onMove } = setup();
    await userEvent.selectOptions(screen.getByLabelText("Statut de Nimbus"), "offer");
    expect(onMove).toHaveBeenCalledWith(1, "offer");
  });

  it("offers analysis only when the offer text is known", async () => {
    const { onAnalyze } = setup();
    const buttons = screen.getAllByRole("button", { name: "Analyser" });
    expect(buttons).toHaveLength(1);
    await userEvent.click(buttons[0]);
    expect(onAnalyze).toHaveBeenCalledWith(APPS[0]);
  });

  it("deletes a card", async () => {
    const { onDelete } = setup();
    await userEvent.click(screen.getByRole("button", { name: "Supprimer Orbitale" }));
    expect(onDelete).toHaveBeenCalledWith(2);
  });
});

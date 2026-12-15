import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, describe, expect, it, vi } from "vitest";
import { MatchPanel } from "./MatchPanel";

const RESULT = {
  score: 72,
  matched: ["Python", "Docker"],
  missing: ["SQL"],
  extra: ["English"],
  text_similarity: 0.4,
  suggestions: ["Mets en avant Python."],
};

function mockFetch(...responses: Response[]) {
  const fetchMock = vi.fn();
  responses.forEach((r) => fetchMock.mockResolvedValueOnce(r));
  vi.stubGlobal("fetch", fetchMock);
  return fetchMock;
}

const json = (body: unknown, status = 200) =>
  new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json" } });

afterEach(() => vi.unstubAllGlobals());

describe("MatchPanel", () => {
  it("sends both texts and shows the explained score", async () => {
    const fetchMock = mockFetch(json(RESULT));
    render(<MatchPanel initialOffer="Python, Docker, SQL" />);
    await userEvent.type(screen.getByLabelText("Ton CV (texte)"), "Python et Docker");
    await userEvent.click(screen.getByRole("button", { name: "Analyser" }));

    expect(await screen.findByText("72")).toBeInTheDocument();
    expect(screen.getByText("SQL")).toHaveClass("chip-missing");
    expect(screen.getByText("Python")).toHaveClass("chip-matched");
    const [url, init] = fetchMock.mock.calls[0];
    expect(url).toBe("/api/match");
    expect(JSON.parse(init.body)).toEqual({
      cv_text: "Python et Docker",
      offer_text: "Python, Docker, SQL",
    });
  });

  it("remembers the CV between visits", async () => {
    mockFetch();
    const { unmount } = render(<MatchPanel />);
    await userEvent.type(screen.getByLabelText("Ton CV (texte)"), "Mon CV");
    unmount();
    render(<MatchPanel />);
    expect(screen.getByLabelText("Ton CV (texte)")).toHaveValue("Mon CV");
  });

  it("explains when AI advice is disabled", async () => {
    mockFetch(json(RESULT), json({ detail: "disabled" }, 503));
    render(<MatchPanel initialOffer="Python" />);
    await userEvent.type(screen.getByLabelText("Ton CV (texte)"), "Python");
    await userEvent.click(screen.getByRole("button", { name: "Analyser" }));
    await userEvent.click(await screen.findByRole("button", { name: /Conseils/ }));
    expect(await screen.findByRole("alert")).toHaveTextContent("désactivés");
  });
});

import { afterEach, describe, expect, it, vi } from "vitest";
import { api, ApiError } from "./api";

afterEach(() => vi.unstubAllGlobals());

const respond = (body: unknown, status: number) =>
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue(
      new Response(body === null ? null : JSON.stringify(body), { status }),
    ),
  );

describe("api", () => {
  it("turns FastAPI validation errors into a readable message", async () => {
    respond({ detail: [{ loc: ["body", "company"], msg: "Field required" }] }, 422);
    const error = await api.create({ company: "", position: "x" }).catch((e) => e);
    expect(error).toBeInstanceOf(ApiError);
    expect(error.status).toBe(422);
    expect(error.message).toBe("company : Field required");
  });

  it("handles empty 204 responses", async () => {
    respond(null, 204);
    await expect(api.remove(3)).resolves.toBeUndefined();
  });
});

import { beforeEach, expect, it, vi } from "vitest";
import { api, formatError } from "../lib/api";

beforeEach(() => {
  vi.unstubAllGlobals();
});

it("never exposes a backend diagnostic through the shared error formatter", () => {
  const error = new Error("SECRET_DATABASE_URL / traceback / provider response");
  expect(formatError(error)).toBe(
    "This feature is temporarily unavailable. You can continue with the local learning experience.",
  );
});

it("replaces server error details with a learner-safe message", async () => {
  vi.stubGlobal(
    "fetch",
    vi.fn().mockResolvedValue({
      ok: false,
      status: 500,
      json: async () => ({ detail: "SECRET_DATABASE_URL / traceback" }),
    }),
  );
  await expect(api("simulate", { robot: {} })).rejects.toThrow(
    "This feature is temporarily unavailable. You can continue with the local learning experience.",
  );
  expect(fetch).toHaveBeenCalledTimes(1);
});

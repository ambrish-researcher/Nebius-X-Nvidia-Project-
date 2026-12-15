import { useLab } from "./store";
import { visualFixture } from "./visual-fixtures";

const wait = (ms: number) =>
  new Promise<void>((resolve) => setTimeout(resolve, ms));
const RETRYABLE = new Set([502, 503, 504]);

/**
 * Retry read-only requests during transient backend restarts.
 * NEVER retry a POST automatically: AI inference may have been billed even
 * when the proxy did not receive its response.
 */
export async function api<T>(
  path: string,
  body?: unknown,
  timeoutMs?: number,
): Promise<T> {
  if (path === "ai" && useLab.getState().visualPreview)
    return visualFixture(body) as T;

  const token =
    typeof window === "undefined"
      ? ""
      : sessionStorage.getItem("lab-access-token") || "";
  const readOnly = body === undefined;
  const attempts = readOnly ? 3 : 1;

  for (let attempt = 0; attempt < attempts; attempt++) {
    try {
      const res = await fetch(`/api/${path}`, {
        method: readOnly ? "GET" : "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { "X-Lab-Token": token } : {}),
        },
        ...(readOnly ? {} : { body: JSON.stringify(body) }),
        signal: AbortSignal.timeout(timeoutMs ?? (readOnly ? 25_000 : 100_000)),
        cache: "no-store",
      });

      if (res.ok) return (await res.json()) as T;

      if (readOnly && RETRYABLE.has(res.status) && attempt < attempts - 1) {
        await wait(750 * 2 ** attempt);
        continue;
      }

      const data: unknown = await res.json().catch(() => ({}));
      if (RETRYABLE.has(res.status)) {
        throw new Error(
          readOnly
            ? "Engineering service is temporarily unavailable. Your project remains in the browser; retry when the backend is ready."
            : "Engineering service did not confirm this request. Check the existing generation status before submitting again to avoid duplicate AI charges.",
        );
      }
      throw new Error("This feature is temporarily unavailable. You can continue with the local learning experience.");
    } catch (error) {
      const transient =
        error instanceof TypeError ||
        (error instanceof DOMException && error.name === "TimeoutError");
      if (readOnly && transient && attempt < attempts - 1) {
        await wait(750 * 2 ** attempt);
        continue;
      }
      if (transient) {
        throw new Error(
           "This feature is temporarily unavailable. You can continue with the local learning experience.",
        );
      }
      throw error;
    }
  }
  throw new Error("This feature is temporarily unavailable. You can continue with the local learning experience.");
}

export function formatError(_e: unknown) {
  return "This feature is temporarily unavailable. You can continue with the local learning experience.";
}

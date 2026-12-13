const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const sessionKey = "evently-session";
const idleBeforeWake = 10 * 60 * 1000;
let lastApiResponse = 0;
let wakeRequest;

async function wakeBackend() {
  const deadline = AbortSignal.timeout(90_000);
  while (!deadline.aborted) {
    try {
      const response = await fetch(`${baseUrl}/health`, {
        cache: "no-store", signal: deadline,
      });
      if (response.ok && (await response.json()).status === "ok") {
        lastApiResponse = Date.now();
        return;
      }
    } catch {
      // A sleeping service can briefly fail to respond before it is ready.
    }
    if (!deadline.aborted) await new Promise((resolve) => setTimeout(resolve, 2_000));
  }
  throw new Error("Evently is taking longer than expected to start. Please try again.");
}

function prepareBackend() {
  if (!baseUrl.startsWith("https://") || Date.now() - lastApiResponse < idleBeforeWake) {
    return Promise.resolve();
  }
  wakeRequest ??= wakeBackend().finally(() => { wakeRequest = undefined; });
  return wakeRequest;
}

export function readSession() {
  try {
    return JSON.parse(sessionStorage.getItem(sessionKey));
  } catch {
    return null;
  }
}

export function writeSession(session) {
  if (session) sessionStorage.setItem(sessionKey, JSON.stringify(session));
  else sessionStorage.removeItem(sessionKey);
}

export async function api(path, { method = "GET", body, signal } = {}) {
  const token = readSession()?.access_token;
  const headers = {};
  if (token) headers.Authorization = `Bearer ${token}`;
  if (body !== undefined) headers["Content-Type"] = "application/json";

  await prepareBackend();
  signal?.throwIfAborted();

  let response;
  try {
    response = await fetch(baseUrl + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal,
    });
    if (response.status >= 500) lastApiResponse = 0;
    else lastApiResponse = Date.now();
  } catch (error) {
    if (error.name === "AbortError") throw error;
    lastApiResponse = 0;
    throw new Error("Could not reach Evently. The server may be waking up. Please try again.");
  }
  if (response.status === 204) return;

  const result = await response.json().catch(() => null);
  if (!response.ok) {
    if (response.status === 401 && token && readSession()?.access_token === token) {
      writeSession(null);
      window.dispatchEvent(new Event("evently-session-expired"));
    }
    const detail = result?.detail;
    const message = Array.isArray(detail)
      ? detail.map(({ loc, msg }) => {
        const field = loc.length > 1 ? String(loc.at(-1)).replaceAll("_", " ") : "";
        return field ? `${field}: ${msg}` : msg;
      }).join(" · ")
      : detail;
    throw new Error(message || "Evently could not complete the request. Please try again.");
  }
  return result;
}

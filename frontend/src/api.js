const baseUrl = import.meta.env.VITE_API_URL || "http://localhost:8000/api";
const sessionKey = "evently-session";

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

  let response;
  try {
    response = await fetch(baseUrl + path, {
      method, headers, body: body === undefined ? undefined : JSON.stringify(body), signal,
    });
  } catch (error) {
    if (error.name === "AbortError") throw error;
    throw new Error("Could not reach Evently. Check your connection and try again.");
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

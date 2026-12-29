/**
 * The one place the frontend calls the backend API.
 *
 * Uses fetch. Requests that need an owner check pass { auth: true }, which
 * adds the signed-in user's Firebase ID token.
 */

export const API_URL = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

export class ApiError extends Error {
  /**
   * @param {string} message  text that is safe to show
   * @param {number} status   HTTP status, or 0 when the server could not be reached
   * @param {string|null} detail  the server's own error message, when it sent one
   */
  constructor(message, status, detail = null) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}

async function defaultAuthHeaders() {
  // Loaded only when needed, so this module has no Firebase import of its own.
  const { authHeaders } = await import('./authHeaders');
  return authHeaders();
}

export function createApiClient({
  baseUrl = API_URL,
  fetchImpl = (...args) => fetch(...args),
  getAuthHeaders = defaultAuthHeaders,
} = {}) {
  async function request(path, { method = 'GET', body, auth = false } = {}) {
    const headers = {};
    if (body !== undefined) headers['Content-Type'] = 'application/json';
    if (auth) Object.assign(headers, await getAuthHeaders());

    let response;
    try {
      response = await fetchImpl(`${baseUrl}${path}`, {
        method,
        headers,
        body: body === undefined ? undefined : JSON.stringify(body),
      });
    } catch {
      throw new ApiError(`Cannot reach backend at ${baseUrl}`, 0);
    }

    const data = await response.json().catch(() => null);
    if (!response.ok) {
      const detail = typeof data?.detail === 'string' ? data.detail : null;
      throw new ApiError(detail || `Request failed (${response.status})`, response.status, detail);
    }
    return data;
  }

  return {
    get: (path, options) => request(path, { ...options, method: 'GET' }),
    post: (path, body, options) => request(path, { ...options, method: 'POST', body }),
    delete: (path, options) => request(path, { ...options, method: 'DELETE' }),
  };
}

export const api = createApiClient();

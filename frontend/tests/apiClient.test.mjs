// Run with: npm test (uses Node's built-in test runner, no extra packages)
import assert from 'node:assert/strict';
import { test } from 'node:test';

import { ApiError, createApiClient } from '../lib/apiClient.js';

function recordingFetch(response) {
  const calls = [];
  const fetchImpl = async (url, init) => {
    calls.push({ url, init });
    if (response instanceof Error) throw response;
    return response;
  };
  return { calls, fetchImpl };
}

function jsonResponse(status, body) {
  return { ok: status >= 200 && status < 300, status, json: async () => body };
}

const noAuth = async () => {
  throw new Error('auth headers should not be requested');
};

test('get sends no auth header unless asked', async () => {
  const { calls, fetchImpl } = recordingFetch(jsonResponse(200, { name: 'Demo' }));
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  const data = await api.get('/api/projects/p1');

  assert.deepEqual(data, { name: 'Demo' });
  assert.equal(calls[0].url, 'https://api.test/api/projects/p1');
  assert.equal(calls[0].init.method, 'GET');
  assert.equal(calls[0].init.headers.Authorization, undefined);
  assert.equal(calls[0].init.body, undefined);
});

test('auth: true adds the bearer token header', async () => {
  const { calls, fetchImpl } = recordingFetch(jsonResponse(200, { messages: [] }));
  const api = createApiClient({
    baseUrl: 'https://api.test',
    fetchImpl,
    getAuthHeaders: async () => ({ Authorization: 'Bearer token-123' }),
  });

  await api.get('/api/projects/p1/history', { auth: true });

  assert.equal(calls[0].init.headers.Authorization, 'Bearer token-123');
});

test('post sends JSON with a content type', async () => {
  const { calls, fetchImpl } = recordingFetch(jsonResponse(200, { response: 'hi' }));
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  await api.post('/api/chat/p1', { message: 'Hello' });

  assert.equal(calls[0].init.method, 'POST');
  assert.equal(calls[0].init.headers['Content-Type'], 'application/json');
  assert.equal(calls[0].init.body, JSON.stringify({ message: 'Hello' }));
});

test('delete with auth uses DELETE and the token', async () => {
  const { calls, fetchImpl } = recordingFetch(jsonResponse(200, { status: 'cleared' }));
  const api = createApiClient({
    baseUrl: 'https://api.test',
    fetchImpl,
    getAuthHeaders: async () => ({ Authorization: 'Bearer t' }),
  });

  await api.delete('/api/projects/p1/history', { auth: true });

  assert.equal(calls[0].init.method, 'DELETE');
  assert.equal(calls[0].init.headers.Authorization, 'Bearer t');
});

test('an error response becomes ApiError with the server detail', async () => {
  const { fetchImpl } = recordingFetch(jsonResponse(403, { detail: 'Not your project' }));
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  await assert.rejects(api.get('/x'), (err) => {
    assert.ok(err instanceof ApiError);
    assert.equal(err.status, 403);
    assert.equal(err.detail, 'Not your project');
    assert.equal(err.message, 'Not your project');
    return true;
  });
});

test('a non-string detail is not shown as the message', async () => {
  const { fetchImpl } = recordingFetch(jsonResponse(422, { detail: [{ msg: 'field required' }] }));
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  await assert.rejects(api.post('/x', {}), (err) => {
    assert.equal(err.status, 422);
    assert.equal(err.detail, null);
    assert.equal(err.message, 'Request failed (422)');
    return true;
  });
});

test('an error with a non-JSON body still rejects cleanly', async () => {
  const fetchImpl = async () => ({
    ok: false,
    status: 502,
    json: async () => {
      throw new SyntaxError('Unexpected token <');
    },
  });
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  await assert.rejects(api.get('/x'), (err) => err.status === 502 && err.detail === null);
});

test('a network failure becomes ApiError with status 0', async () => {
  const { fetchImpl } = recordingFetch(new TypeError('fetch failed'));
  const api = createApiClient({ baseUrl: 'https://api.test', fetchImpl, getAuthHeaders: noAuth });

  await assert.rejects(api.get('/x'), (err) => {
    assert.equal(err.status, 0);
    assert.equal(err.message, 'Cannot reach backend at https://api.test');
    return true;
  });
});

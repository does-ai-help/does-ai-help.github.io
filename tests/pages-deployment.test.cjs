const { test } = require('node:test');
const assert = require('node:assert/strict');
const { deployPages } = require('../scripts/pages-deployment.cjs');

function fixture(statuses = ['succeed']) {
  const calls = [], outputs = {}, secrets = [], logs = [];
  return {
    calls, outputs, secrets, logs,
    args: {
      artifactId: '12345', maxPolls: 2, wait: async () => {},
      context: { repo: { owner: 'example', repo: 'review' }, sha: 'release-commit' },
      core: {
        getIDToken: async () => 'private-oidc-token',
        setSecret: value => secrets.push(value),
        setOutput: (key, value) => { outputs[key] = value; },
        info: value => logs.push(value)
      },
      github: { request: async (route, params) => {
        calls.push({ route, params });
        if (route.endsWith('/cancel')) return { data: {} };
        if (route.startsWith('POST')) {
          return { data: { id: 'deployment-id', page_url: 'https://example.github.io/' } };
        }
        return { data: { status: statuses.shift() || 'queued' } };
      } }
    }
  };
}

test('deploys the exact producer ID with OIDC and exposes the page URL', async () => {
  const f = fixture();
  await deployPages(f.args);
  assert.equal(f.calls[0].params.artifact_id, 12345);
  assert.equal(f.calls[0].params.pages_build_version, 'release-commit');
  assert.equal(f.calls[0].params.oidc_token, 'private-oidc-token');
  assert.deepEqual(f.secrets, ['private-oidc-token']);
  assert.equal(f.outputs.page_url, 'https://example.github.io/');
  assert.ok(f.logs.every(line => !line.includes('private-oidc-token')));
  assert.ok(f.calls.every(call => !call.route.includes('/artifacts')));
});

test('rejects invalid package IDs before obtaining a token', async () => {
  for (const id of ['', undefined, 'wrong', '0', '-1', '1.5', '9007199254740992']) {
    const f = fixture();
    await assert.rejects(deployPages({ ...f.args, artifactId: id }), /package ID/);
    assert.equal(f.calls.length, 0);
    assert.equal(f.secrets.length, 0);
  }
});

test('polls pending deployments until they succeed', async () => {
  const f = fixture(['queued', 'succeed']);
  await deployPages(f.args);
  assert.equal(f.calls.filter(call => call.route.startsWith('GET')).length, 2);
});

test('does not report a terminal failure as success', async () => {
  for (const status of ['deployment_failed', 'deployment_content_failed', 'deployment_cancelled', 'deployment_lost']) {
    const f = fixture([status]);
    await assert.rejects(deployPages(f.args), new RegExp(status));
  }
});

test('cancels a deployment after bounded polling', async () => {
  const f = fixture(['queued', 'queued']);
  await assert.rejects(deployPages(f.args), /polling limit/);
  assert.ok(f.calls.at(-1).route.endsWith('/cancel'));
  assert.equal(f.calls.at(-1).params.deploymentId, 'deployment-id');
});

test('propagates API authorization errors rather than bypassing them', async () => {
  const f = fixture();
  f.args.github.request = async () => { throw new Error('403 Forbidden'); };
  await assert.rejects(deployPages(f.args), /403 Forbidden/);
});

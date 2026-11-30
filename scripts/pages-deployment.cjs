async function deployPages({ github, core, context, artifactId,
  wait = ms => new Promise(resolve => setTimeout(resolve, ms)), maxPolls = 60 }) {
  const id = Number(artifactId);
  if (!Number.isSafeInteger(id) || id <= 0) {
    throw new Error('Missing uploaded Pages package ID');
  }
  const token = await core.getIDToken();
  core.setSecret(token);
  const params = { ...context.repo };
  // Use the producer's exact ID, avoiding the separate artifact-name lookup service.
  const { data } = await github.request('POST /repos/{owner}/{repo}/pages/deployments', {
    ...params, artifact_id: id, pages_build_version: context.sha, oidc_token: token
  });
  const deploymentId = data.id || data.status_url?.split('/').pop() || context.sha;
  core.setOutput('page_url', data.page_url || '');
  const finalErrors = new Set([
    'deployment_failed', 'deployment_content_failed', 'deployment_cancelled', 'deployment_lost'
  ]);
  for (let attempt = 0; attempt < maxPolls; attempt++) {
    await wait(5000);
    const { data: status } = await github.request('GET /repos/{owner}/{repo}/pages/deployments/{deploymentId}', {
      ...params, deploymentId
    });
    core.info(`Pages deployment: ${status.status}`);
    if (status.status === 'succeed') return;
    if (finalErrors.has(status.status)) {
      throw new Error(`Pages deployment failed: ${status.status}`);
    }
  }
  await github.request('POST /repos/{owner}/{repo}/pages/deployments/{deploymentId}/cancel', {
    ...params, deploymentId
  });
  throw new Error('Pages deployment polling limit reached');
}

module.exports = { deployPages };

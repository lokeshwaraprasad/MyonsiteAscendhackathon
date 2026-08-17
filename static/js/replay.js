async function runReplay() {
  showLoading(true);
  try {
    const payload = JSON.parse(document.getElementById('replayJson').value);
    const data = await apiFetch('/events/replay', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    lastReplayResult = data;
    document.getElementById('replayResult').innerHTML = `
      <div class="text-cyan"><strong>Replay ID:</strong> ${data.replay_id}</div>
      <div><strong>Input Hash:</strong> <code>${data.input_hash}</code></div>
      <div><strong>Output Hash:</strong> <code>${data.output_hash}</code></div>
      <div><strong>Decisions:</strong> ${data.decisions.length}</div>
      <div><strong>Deterministic:</strong> ${data.deterministic ? 'YES' : 'NO'}</div>`;
    showToast('Replay completed successfully', 'success');
  } catch (e) {
    showToast('Replay failed: ' + e.message, 'error');
  } finally {
    showLoading(false);
  }
}

async function compareReplay() {
  if (!lastReplayResult) {
    showToast('Run a replay first', 'error');
    return;
  }
  showLoading(true);
  try {
    const payload = JSON.parse(document.getElementById('replayJson').value);
    const data = await apiFetch('/events/replay', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    const match = data.output_hash === lastReplayResult.output_hash;
    document.getElementById('replayResult').innerHTML += `
      <hr>
      <div class="${match ? 'text-success' : 'text-danger'}">
        <strong>Compare:</strong> Output hashes ${match ? 'MATCH ✓' : 'DIFFER ✗'}
      </div>
      <div class="small">Previous: ${lastReplayResult.output_hash.substring(0,32)}...</div>
      <div class="small">Current:  ${data.output_hash.substring(0,32)}...</div>`;
    showToast(match ? 'Deterministic replay confirmed' : 'Hash mismatch detected', match ? 'success' : 'error');
    lastReplayResult = data;
  } catch (e) {
    showToast(e.message, 'error');
  } finally {
    showLoading(false);
  }
}

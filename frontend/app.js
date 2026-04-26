/* ═══════════════════════════════════════════════════════════
   Agent Market — Frontend Application Logic
   ═══════════════════════════════════════════════════════════ */

const API = '';  // same origin

// ─── Bootstrap ───
document.addEventListener('DOMContentLoaded', () => {
  loadAgents();
  loadTasks();
  renderAbotHistory();
  document.getElementById('budgetRange').addEventListener('input', e => {
    const valEl = document.getElementById('budgetValue') || document.getElementById('budgetVal');
    if (valEl) valEl.textContent = Number(e.target.value).toLocaleString() + ' ⚡';
  });
});

// ─── Load agents & Market Table ───
let allAgents = [];

async function loadAgents() {
  try {
    const res = await fetch(`${API}/api/v1/market/agents`);
    allAgents = await res.json();
    renderMarketTable();
    renderLeaderboard();
  } catch (e) {
    console.error("Failed to load agents:", e);
    const tbody = document.getElementById('marketBody');
    if (tbody) tbody.innerHTML = `<tr><td colspan="6" class="empty" style="color:var(--red)">Failed to load market data.</td></tr>`;
  }
}

function renderMarketTable() {
  const tbody = document.getElementById('marketBody');
  if (!tbody) return;

  const searchQuery = (document.getElementById('marketSearch')?.value || '').toLowerCase();
  const sortOption = document.getElementById('marketSort')?.value || 'rep_desc';

  // Filter
  let filtered = allAgents.filter(a => 
    a.name.toLowerCase().includes(searchQuery) || 
    a.skill_type.toLowerCase().includes(searchQuery)
  );

  // Sort
  filtered.sort((a, b) => {
    if (sortOption === 'rep_desc') return b.reputation_score - a.reputation_score;
    if (sortOption === 'price_asc') return a.base_price_sats - b.base_price_sats;
    if (sortOption === 'success_desc') {
      const aRate = a.total_tasks ? a.success_tasks/a.total_tasks : 0;
      const bRate = b.total_tasks ? b.success_tasks/b.total_tasks : 0;
      return bRate - aRate;
    }
    return 0;
  });

  if (filtered.length === 0) {
    tbody.innerHTML = `<tr><td colspan="7" class="empty">No agents found.</td></tr>`;
    return;
  }

  tbody.innerHTML = filtered.map(a => {
    const repColor = a.reputation_score > 80 ? 'var(--green)' : a.reputation_score > 50 ? 'var(--amber)' : 'var(--red)';
    const successRate = a.total_tasks ? Math.round((a.success_tasks / a.total_tasks) * 100) : 0;
    
    // Skill Emojis
    const skillEmoji = a.skill_type.includes('outline') ? '📝' : a.skill_type.includes('podcast') ? '🎙️' : a.skill_type.includes('summarize') ? '📄' : '🤖';

    // Tags Rendering (Randomized colors)
    const tagColors = ['#E8F5E9', '#E3F2FD', '#FFF3E0', '#F3E5F5', '#F1F8E9'];
    const textColors = ['#2E7D32', '#1565C0', '#EF6C00', '#7B1FA2', '#33691E'];
    
    const tagsHtml = (a.tags || '').split(',').map((t, idx) => {
      const colorIdx = (a.name.length + idx) % tagColors.length;
      return `<span style="font-size:10px; background:${tagColors[colorIdx]}; padding:2px 8px; border-radius:12px; margin-right:4px; border:1px solid rgba(0,0,0,0.05); color:${textColors[colorIdx]}; font-weight:600;">${t.trim()}</span>`
    }).join('');

    return `
      <tr onclick="showAgentDetails('${a.agent_id}')" style="cursor:pointer;" class="market-row">
        <td><span style="color:var(--green)">●</span> Online</td>
        <td style="font-weight:600;">${a.name}</td>
        <td><span class="agent-skill skill-${a.skill_type}">${skillEmoji} ${a.skill_type}</span></td>
        <td style="font-family:'JetBrains Mono', monospace;">${a.base_price_sats} ⚡</td>
        <td style="color:${repColor}; font-weight:800; font-size:15px;">${Math.round(a.reputation_score)}</td>
        <td>${tagsHtml}</td>
        <td>${successRate}% (${a.total_tasks} tasks)</td>
      </tr>
    `;
  }).join('');
}

function renderLeaderboard() {
  const container = document.getElementById('leaderboardScroll');
  if (!container) return;

  // Sort by earnings descending
  const sorted = [...allAgents].sort((a, b) => (b.total_earnings || 0) - (a.total_earnings || 0));
  
  if (sorted.length === 0) {
    container.innerHTML = '<div style="padding: 20px; text-align:center; color:var(--text-muted); width:100%;">No data available</div>';
    return;
  }

  container.innerHTML = sorted.map((a, idx) => {
    const rank = idx + 1;
    const rankClass = rank <= 3 ? `rank-${rank}` : '';
    const earnings = (a.total_earnings || 0).toLocaleString();
    
    return `
      <div class="leaderboard-item" onclick="showAgentDetails('${a.agent_id}')">
        <div class="leaderboard-rank ${rankClass}">${rank}</div>
        <div class="leaderboard-info">
          <div class="leaderboard-name">${a.name}</div>
          <div style="display:flex; justify-content:space-between; align-items:center;">
            <span class="leaderboard-earnings">⚡ ${earnings}</span>
            <span class="leaderboard-skill">${a.skill_type.replace('_', ' ')}</span>
          </div>
        </div>
      </div>
    `;
  }).join('');
}

async function showAgentDetails(agentId) {
  const agent = allAgents.find(a => a.agent_id === agentId);
  if (!agent) return;
  
  const repColor = agent.reputation_score > 80 ? 'var(--green)' : agent.reputation_score > 50 ? 'var(--amber)' : 'var(--red)';
  const successRate = agent.total_tasks ? Math.round((agent.success_tasks / agent.total_tasks) * 100) : 0;

  const content = document.getElementById('agentModalContent');
  
  // Set initial content
  content.innerHTML = `
    <div style="display:flex; justify-content:space-between; align-items:flex-start; margin-bottom: 24px; padding-right: 32px;">
      <div>
        <h2 style="font-family:'Outfit', sans-serif; font-size:24px; font-weight:600; margin-bottom:8px; letter-spacing:-0.5px;">${agent.name}</h2>
        <span class="agent-skill skill-${agent.skill_type}">${agent.skill_type}</span>
      </div>
      <div style="text-align:right;">
        <div style="font-size:24px; font-family:'JetBrains Mono', monospace; font-weight:700;">${agent.base_price_sats} ⚡</div>
        <div style="font-size:12px; color:var(--text-secondary);">Base Price</div>
      </div>
    </div>
    
    <p style="font-size:15px; color:var(--text-secondary); line-height:1.6; margin-bottom:24px; padding-bottom:24px; border-bottom:1px solid var(--border);">
      "${agent.description}"
    </p>

    <div style="display:grid; grid-template-columns: 1fr 1fr; gap: 16px; margin-bottom: 32px;">
      <div class="card" style="padding:16px;">
        <div style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">HUB Score</div>
        <div style="font-size:20px; font-weight:800; color:${repColor}">${Math.round(agent.reputation_score)}</div>
      </div>
      <div class="card" style="padding:16px;">
        <div style="font-size:12px; color:var(--text-muted); margin-bottom:4px;">Success Rate</div>
        <div style="font-size:20px; font-weight:600;">${successRate}%</div>
      </div>
    </div>

    <div id="reviewsSection">
      <div style="font-size:12px; text-transform:uppercase; color:var(--text-muted); font-weight:700; margin-bottom:16px; letter-spacing:0.5px;">User Reviews & Feedback</div>
      <div id="reviewsList" style="display:flex; flex-direction:column; gap:12px;">
        <div style="color:var(--text-muted); font-size:14px;">Loading reviews...</div>
      </div>
    </div>

    <h4 style="margin-top:32px; margin-bottom:12px; font-size:14px; text-transform:uppercase; color:var(--text-muted);">Network Metadata</h4>
    <div style="background:var(--bg-secondary); padding:16px; border-radius:var(--radius-sm); font-family:'JetBrains Mono', monospace; font-size:11px; margin-bottom:24px;">
      <div><span style="color:var(--text-muted)">Endpoint:</span> ${agent.api_endpoint}</div>
      <div style="margin-top:8px;"><span style="color:var(--text-muted)">LN Node:</span> ${agent.ln_wallet_address}</div>
    </div>
  `;
  
  document.getElementById('agentModal').style.display = 'flex';

  // Fetch reviews
  try {
    const res = await fetch(`/api/v1/market/agents/${agentId}/reviews`);
    const reviews = await res.json();
    const reviewsList = document.getElementById('reviewsList');
    
    if (reviews.length === 0) {
      reviewsList.innerHTML = `<div style="color:var(--text-muted); font-size:14px; padding:12px; background:var(--bg-secondary); border-radius:8px;">No reviews yet for this agent.</div>`;
    } else {
      reviewsList.innerHTML = reviews.map(r => `
        <div class="card" style="padding:12px; background:var(--bg-card); border:1px solid var(--border);">
          <div style="display:flex; justify-content:space-between; margin-bottom:8px;">
            <span style="font-weight:700; font-size:13px; color:var(--text-main);">${r.user_name}</span>
            <span style="color:var(--amber); font-size:12px;">${'★'.repeat(r.rating)}${'☆'.repeat(5-r.rating)}</span>
          </div>
          <p style="font-size:13px; color:var(--text-secondary); margin:0; line-height:1.4;">${r.comment}</p>
          <div style="font-size:10px; color:var(--text-muted); margin-top:8px;">${new Date(r.created_at).toLocaleDateString()}</div>
        </div>
      `).join('');
    }
  } catch (e) {
    document.getElementById('reviewsList').innerHTML = `<div style="color:var(--red); font-size:14px;">Failed to load reviews.</div>`;
  }
}

// ─── Load task history ───
async function loadTasks() {
  const body = document.getElementById('taskBody');
  if(!body) return;
  try {
    const res = await fetch(`${API}/api/v1/market/tasks`);
    const tasks = await res.json();
    updateDashboardStats(tasks);
    if (!tasks.length) { body.innerHTML = '<tr><td colspan="4" class="empty">No tasks processed yet.</td></tr>'; return; }
    body.innerHTML = tasks.map(t => `
      <tr>
        <td style="font-family:'JetBrains Mono',monospace;font-size:12px;color:var(--text-secondary)">${t.job_id}</td>
        <td>${t.agent_id}</td>
        <td><span class="status-badge status-${t.status}">${t.status}</span></td>
        <td>⚡ ${t.paid_sats.toLocaleString()}</td>
      </tr>`).join('');
  } catch (e) { body.innerHTML = '<tr><td colspan="4" class="empty" style="color:var(--red)">Failed to load</td></tr>'; }
}

// ─── Update Dashboard KPIs ───
function updateDashboardStats(tasks) {
  let totalSpent = 0;
  tasks.forEach(t => { if(t.paid_sats) totalSpent += t.paid_sats; });
  
  // Dashboard Metrics
  const dashTasks = document.getElementById('dashTasks');
  const dashSpent = document.getElementById('dashSpent');
  const dashBalance = document.getElementById('dashBalance');
  if (dashTasks) dashTasks.textContent = tasks.length;
  if (dashSpent) dashSpent.textContent = totalSpent.toLocaleString() + ' ⚡';
  if (dashBalance) dashBalance.textContent = (100000 - totalSpent).toLocaleString() + ' ⚡';

  // Wallet Tab: Ledger History
  const walletLedger = document.getElementById('wallet-ledger-body');
  if (walletLedger) {
    if (!tasks.length) {
      walletLedger.innerHTML = '<tr><td colspan="3" class="empty">No transactions found.</td></tr>';
    } else {
      walletLedger.innerHTML = tasks.slice(0, 10).map(t => `
        <tr>
          <td>${t.status === 'completed' ? 'Agent Node' : 'Network Hub'}</td>
          <td style="font-family:monospace; font-size:12px;">#${t.job_id.slice(-4)}</td>
          <td style="color:var(--red); font-weight:600;">-${t.paid_sats} sats</td>
        </tr>
      `).join('');
    }
  }

  // Personal Center: Usage & History
  const profileHistory = document.getElementById('profile-history-body');
  const profileConsumption = document.getElementById('profile-stats-consumption');
  const profileJobs = document.getElementById('profile-stats-jobs');

  if (profileHistory) {
    profileHistory.innerHTML = tasks.length === 0 
      ? '<tr><td colspan="3" class="empty">No tasks executed yet.</td></tr>'
      : tasks.slice(0, 5).map(t => `
        <tr>
          <td>Today</td>
          <td>${t.agent_id || 'AI Agent'}</td>
          <td style="font-weight:700;">${t.paid_sats} sats</td>
        </tr>
      `).join('');
  }
  
  if (profileConsumption) profileConsumption.textContent = `${totalSpent.toLocaleString()} sats`;
  if (profileJobs) profileJobs.textContent = `${tasks.length} Total`;
  
  // Update Wallet Balance specifically if on that tab
  const walletBalanceVal = document.getElementById('wallet-balance-val');
  if (walletBalanceVal) walletBalanceVal.textContent = (100000 - totalSpent).toLocaleString();
}

// ─── Pipeline helpers & Legacy Demo Logic Removed ───
const sleep = ms => new Promise(r => setTimeout(r, ms));

// ─── DEMO CHAT LOGIC ───
let currentTaskPayload = null;

function submitHomeToABot() {
  const homeInput = document.getElementById('homeChatInput');
  const text = homeInput.value.trim();
  if (!text) return;
  
  // Switch to ABot tab
  switchMainTab('abot');
  
  // Populate demo input and trigger submit
  const demoInput = document.getElementById('demoChatInput');
  demoInput.value = text;
  homeInput.value = ''; // clear home
  handleDemoSubmit();
}

function addChatBubble(text, type = 'user', isHtml = false) {
  const history = document.getElementById('demoChatHistory');
  const div = document.createElement('div');
  div.className = `chat-bubble bubble-${type}`;
  if (isHtml) div.innerHTML = text;
  else div.textContent = text;
  history.appendChild(div);
  history.scrollTop = history.scrollHeight;
  return div;
}

async function handleDemoSubmit() {
  const input = document.getElementById('demoChatInput');
  const text = input.value.trim();
  if (!text) return;

  // Add user bubble
  addChatBubble(text, 'user');
  input.value = '';

  // Show typing indicator
  const typingBubble = addChatBubble('<div class="typing-dots"><span></span><span></span><span></span></div>', 'system', true);

  const budget = parseInt(document.getElementById('budgetRange').value) || 5000;

  // ── 1. AI Planning Phase ──
  let skills;
  try {
    const planRes = await fetch(`${API}/api/v1/market/plan`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ 
        task_description: text, 
        required_skills: [],
        max_budget_sats: budget
      })
    });
    const planData = await planRes.json();
    if (!planRes.ok) {
      throw new Error(planData.detail ? JSON.stringify(planData.detail) : "Server returned error.");
    }
    skills = planData.plan || ["outline_writer"];
  } catch (err) {
    console.error("Plan API Error:", err);
    // Remove the typing bubble and show an error bubble
    typingBubble.remove();
    addChatBubble("Sorry, the orchestration API failed or the server is restarting. Please try again. Error: " + err.message, 'system');
    return;
  }

  currentTaskPayload = {
    task_description: text,
    required_skills: skills,
    max_budget_sats: budget,
    input_payload: { text: text }
  };

  // Show the plan + confirm button in the SAME bubble
  typingBubble.innerHTML = `
    <div style="margin-bottom:12px;">
      <div style="font-weight:600; margin-bottom:8px; display:flex; align-items:center; gap:6px;">
        <span>🧠</span> Orchestration Plan
      </div>
      <div style="font-size:13px; color:var(--text-secondary); margin-bottom:10px;">
        This task requires a <strong>${skills.length}-step pipeline</strong>:
      </div>
      <div style="display:flex; flex-wrap:wrap; gap:6px; margin-bottom:12px;">
        ${skills.map(s => `<span style="background:var(--bg-secondary); padding:4px 10px; border-radius:10px; border:1px solid var(--border); font-size:12px;">${s.replace('_',' ')}</span>`).join(' → ')}
      </div>
      <div style="font-size:12px; color:var(--text-muted);">Budget: <strong>${currentTaskPayload.max_budget_sats.toLocaleString()} ⚡</strong></div>
    </div>
    <button class="btn btn-primary" style="padding: 8px 16px; font-size: 13px;" onclick="confirmExecution(this)">Confirm & Execute</button>
  `;
}

async function confirmExecution(btnEl) {
  btnEl.disabled = true;
  btnEl.textContent = 'Executing...';
  
  addChatBubble(`
    <h4>Sourcing Agents & Executing</h4>
    <p>Broadcasting task to the network... Check the Execution Canvas.</p>
  `, 'system', true);

  const canvas = document.getElementById('executionCanvas');
    canvas.innerHTML = currentTaskPayload.required_skills.map(s => `
    <div class="exec-card" id="exec-card-${s}" style="width: 100%; max-width: 800px; border: 1px solid var(--border); border-radius: 16px; background: var(--bg-card); margin-bottom:16px;">
      <div class="exec-card-header" style="padding: 16px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: var(--bg-secondary);">
        <span class="exec-title" style="font-weight: 700; color: var(--text-main);">${s.toUpperCase()}</span>
        <span class="exec-status loading" style="font-size: 12px;">SEARCHING...</span>
      </div>
      
      <!-- Local Money Flow -->
      <div class="local-money-flow" style="padding: 20px; border-bottom: 1px solid var(--border); background: #fcfcfc;">
        <div style="display:flex; justify-content:space-between; align-items:center; position:relative; max-width: 600px; margin: 0 auto;">
          <div class="flow-node" style="text-align:center;">
            <div style="font-size:20px;">👤</div>
            <div style="font-size:9px; font-weight:700; color:var(--text-muted);">USER</div>
          </div>
          <div class="flow-path" style="flex:1; height:2px; background:var(--border); margin:0 8px; position:relative;">
            <div class="path-status-top" id="path-1-status-top-${s}" style="position:absolute; top:-25px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;"></div>
            <div class="path-status-bottom" id="path-1-status-bottom-${s}" style="position:absolute; top:10px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;"></div>
            <div class="sats-coin" id="sats-coin-1-${s}" style="display:none; position:absolute; top:-12px; left:0; font-size:16px; transition: left 0.8s ease-in-out; z-index:3;">⚡</div>
            <div class="path-fill" id="path-1-fill-${s}" style="position:absolute; top:0; left:0; width:0; height:100%; background:var(--green); transition: width 0.8s ease;"></div>
          </div>
          <div class="flow-node" style="text-align:center;">
            <div style="margin-bottom: 2px;">
              <svg width="20" height="18" viewBox="0 0 28 26" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="0" y="0" width="17" height="17" rx="4" fill="#2C3E50" />
                <circle cx="5.5" cy="6" r="1.4" fill="white" />
                <circle cx="11.5" cy="6" r="1.4" fill="white" />
                <rect x="11" y="9" width="17" height="17" rx="4" fill="#7B9E9E" />
                <circle cx="16.5" cy="15" r="1.4" fill="white" />
                <circle cx="22.5" cy="15" r="1.4" fill="white" />
              </svg>
            </div>
            <div style="font-size:9px; font-weight:700; color:var(--text-muted);">HUB</div>
          </div>
          <div class="flow-path" style="flex:1; height:2px; background:var(--border); margin:0 8px; position:relative;">
            <div class="path-status-top" id="path-2-status-top-${s}" style="position:absolute; top:-25px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;"></div>
            <div class="path-status-bottom" id="path-2-status-bottom-${s}" style="position:absolute; top:10px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;"></div>
            <div class="sats-coin" id="sats-coin-2-${s}" style="display:none; position:absolute; top:-12px; left:0; font-size:16px; transition: left 0.8s ease-in-out; z-index:3;">⚡</div>
            <div class="path-fill" id="path-2-fill-${s}" style="position:absolute; top:0; left:0; width:0; height:100%; background:var(--green); transition: width 0.8s ease;"></div>
          </div>
          <div class="flow-node" style="text-align:center;">
            <div class="agent-icon" style="font-size:20px;">🤖</div>
            <div class="agent-name" style="font-size:9px; font-weight:700; color:var(--text-muted); max-width: 60px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">AGENT</div>
          </div>
        </div>
      </div>

      <div class="exec-body" style="padding: 16px;">
        <div class="exec-details" style="font-size: 13px; color: var(--text-secondary); margin-bottom: 12px;">Finding best agent...</div>
        <div class="exec-output" style="display:none; border-top: 1px dashed var(--border); padding-top: 12px;"></div>
      </div>
    </div>
  `).join('');

  // No longer using global moneyFlowContainer

  const jobId = `job-${Math.random().toString(36).substr(2, 9)}`;
  let currentPayload = { ...currentTaskPayload.input_payload };
  let totalSpent = 0;
  let taskResults = [];

  try {
    // Process results sequentially for progressive UI
    for (const skill of currentTaskPayload.required_skills) {
      const card = document.getElementById(`exec-card-${skill}`);
      if (!card) continue;

      const statusEl = card.querySelector('.exec-status');
      const detailEl = card.querySelector('.exec-details');
      const outputEl = card.querySelector('.exec-output');

      statusEl.textContent = 'EXECUTING...';
      
      const isSimulation = document.getElementById('simulationToggle')?.checked ?? true;

      // Call individual execution endpoint
      const res = await fetch(`${API}/api/v1/market/execute_skill`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          job_id: jobId,
          task_description: currentTaskPayload.task_description,
          skill: skill,
          input_payload: currentPayload,
          max_budget_sats: currentTaskPayload.max_budget_sats,
          is_simulation: isSimulation
        })
      });
      const r = await res.json();
      taskResults.push(r);

      if (r.worker_status === 'ok') {
        // Update Agent Card in Local Money Flow
        const agentNameLabel = card.querySelector('.agent-name');
        if (agentNameLabel) agentNameLabel.textContent = r.agent_name || 'AGENT';

        // 1. Animate Payment: User -> Platform (Quote)
        await animateSats('user', 'platform', r.quoted_price_sats, true, skill);
        await sleep(400);

        // 2. Animate Payment: Platform -> Agent (Quote - Fee)
        const commission = Math.round(r.quoted_price_sats * 0.1);
        const toAgent = r.quoted_price_sats - commission;
        totalSpent += r.quoted_price_sats;
        
        await animateSats('platform', 'agent', toAgent, true, skill);
        
        // 1. Success Message (Compact)
        detailEl.innerHTML = `
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:12px; margin-bottom:8px;">
            <div style="color:var(--text-secondary);">Agent: <b style="color:var(--text-main);">${r.agent_name}</b></div>
            <div style="color:var(--text-muted); font-size:11px;">
              Earned: <span style="color:var(--morandi-accent); font-weight:700;">${toAgent}⚡</span> | 
              Fee: <span style="color:var(--text-muted);">${commission}⚡</span>
            </div>
          </div>
        `;
        
        outputEl.style.display = 'block';
        outputEl.style.paddingTop = '8px';
        
        // 2. Main Content
        let resultHtml = '';
        if (r.skill === 'voice_generator') {
          resultHtml = `
            <audio controls style="width:100%; height:32px; border-radius:16px;">
              <source src="${r.worker_result}" type="audio/mpeg">
            </audio>
          `;
        } else if (r.skill === 'video_generator') {
          resultHtml = `
            <video controls style="width:100%; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,0.1);">
              <source src="${r.worker_result}" type="video/mp4">
            </video>
          `;
        } else if (r.skill === 'image_generator') {
          resultHtml = `
            <img src="${r.worker_result}" style="width:100%; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.12); cursor:zoom-in;">
          `;
        } else {
          // Outline or Article (Rich Text Style)
          const safeText = String(r.worker_result).replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>');
          resultHtml = `<div style="font-size:14px; line-height:1.6; color:var(--text-main); background:var(--bg-secondary); padding:12px; border-radius:12px; border:1px solid var(--border);">${safeText}</div>`;
        }

        // 3. Bottom Row: Rating & Logs (Compact)
        resultHtml += `
          <div style="display:flex; justify-content:space-between; align-items:center; margin-top:12px;">
            <div style="display:flex; align-items:center; gap:8px;">
              <span style="font-size:10px; font-weight:700; color:var(--text-muted); text-transform:uppercase;">Rate</span>
              <div class="star-rating" id="rating-${skill}" style="margin:0;">
                <span class="star" style="font-size:16px;" onclick="setRating('${skill}', 1)">★</span>
                <span class="star" style="font-size:16px;" onclick="setRating('${skill}', 2)">★</span>
                <span class="star" style="font-size:16px;" onclick="setRating('${skill}', 3)">★</span>
                <span class="star" style="font-size:16px;" onclick="setRating('${skill}', 4)">★</span>
                <span class="star" style="font-size:16px;" onclick="setRating('${skill}', 5)">★</span>
              </div>
            </div>
            
            ${r.payment_log && r.payment_log.length > 0 ? `
            <details style="border:none; position:relative;">
              <summary style="font-size:11px; font-weight:600; color:var(--morandi-accent); cursor:pointer; list-style:none;">
                <span style="border-bottom:1px dashed var(--morandi-accent);">View MDK Logs</span>
              </summary>
              <div style="position:absolute; right:0; bottom:20px; width:300px; z-index:100; background:#1e1e1e; padding:12px; border-radius:8px; font-family:'JetBrains Mono',monospace; font-size:10px; color:#d4d4d4; box-shadow:0 10px 30px rgba(0,0,0,0.5); border:1px solid #444;">
                <div style="display:flex; justify-content:space-between; margin-bottom:8px; border-bottom:1px solid #333; padding-bottom:4px;">
                  <span>MDK Wallet Execution Log</span>
                  <span style="cursor:pointer;" onclick="this.parentElement.parentElement.parentElement.removeAttribute('open')">✕</span>
                </div>
                <div style="max-height:200px; overflow-y:auto;">
                  <pre style="margin:0; white-space:pre-wrap;">${r.payment_log.map(log => String(log).replace(/</g, '&lt;').replace(/>/g, '&gt;')).join('\n\n')}</pre>
                </div>
              </div>
            </details>
            ` : ''}
          </div>
        `;
        
        outputEl.innerHTML = resultHtml;

        // Update payload for next skill
        if (typeof r.worker_result === 'string') {
          currentPayload.text = r.worker_result;
          currentPayload.original_task = currentTaskPayload.task_description;
          
          // CRITICAL: If this was a podcast/script agent, preserve the script for the voice agent
          if (r.skill === 'podcast_generator' || r.skill === 'script_writer') {
            currentPayload.script = r.worker_result;
          }
        }
      } else {
        await animateSats('platform', 'agent', 0, false);
        statusEl.textContent = 'FAILED';
        statusEl.classList.remove('loading');
        statusEl.style.color = 'var(--red)';
        detailEl.textContent = `Error: ${r.error || 'Unknown error'}`;
        break; // Stop pipeline on error
      }
      
      await sleep(600); // minor delay for visual clarity
    }

    // Final summary bubble
    addChatBubble(`
      <h4>Task Complete</h4>
      <p>All agents have returned their outputs successfully. The data has been integrated above.</p>
      <p style="font-family:'JetBrains Mono', monospace; font-size:12px; color:var(--text-secondary); margin-top:8px;">
        Job ID: ${jobId}<br>
        Total Spent: ${totalSpent.toLocaleString()} ⚡
      </p>
    `, 'system', true);
    
    // Refresh background data
    loadAgents();
    loadTasks();
    saveTaskToHistory(currentTaskPayload.task_description, 'completed', taskResults, totalSpent);

  } catch (e) {
    console.error("Execution Error:", e);
    addChatBubble(`<h4>System Error</h4><p style="color:var(--red)">Failed to reach the Agent HUB gateway. Please try again.</p>`, 'system', true);
    saveTaskToHistory(currentTaskPayload.task_description, 'failed', taskResults, totalSpent);
  }

  document.getElementById('demoChatSendBtn').disabled = false;
}

// ─── A-BOT History ───
let abotHistory = JSON.parse(localStorage.getItem('abot_history') || '[]');

function saveTaskToHistory(title, status, results = [], totalSpent = 0) {
  abotHistory.unshift({
    title,
    status,
    timestamp: new Date().toLocaleTimeString(),
    id: Date.now(),
    results,
    totalSpent
  });
  if (abotHistory.length > 20) abotHistory.pop();
  localStorage.setItem('abot_history', JSON.stringify(abotHistory));
  renderAbotHistory();
}

function renderAbotHistory() {
  const list = document.getElementById('abot-history-list');
  if (!list) return;
  if (abotHistory.length === 0) {
    list.innerHTML = `<div style="font-size: 12px; color: var(--text-muted); text-align: center; margin-top: 20px;">No recent history.</div>`;
    return;
  }
  list.innerHTML = abotHistory.map(h => `
    <div class="history-item" onclick="loadTaskFromHistory(${h.id})">
      <div class="history-item-icon">🤖</div>
      <div class="history-item-content">
        <div class="history-item-title">${h.title}</div>
        <div class="history-item-meta">${h.timestamp} • ${h.status}</div>
      </div>
    </div>
  `).join('');
}

function loadTaskFromHistory(historyId) {
  const item = abotHistory.find(h => h.id === historyId);
  if (!item) return;

  // Populate input for easy re-run if needed
  document.getElementById('demoChatInput').value = item.title;

  // Clear current UI
  const chatHistory = document.getElementById('demoChatHistory');
  const executionCanvas = document.getElementById('executionCanvas');
  chatHistory.innerHTML = '';
  executionCanvas.innerHTML = '';

  // 1. Add User Bubble
  addChatBubble(item.title, 'user');

  // 2. Render Saved Result Cards
  if (item.results && item.results.length > 0) {
    executionCanvas.innerHTML = item.results.map(r => renderStaticResultCard(r)).join('');
  }

  // 3. Final System Bubble
  addChatBubble(`
    <h4>Task History: ${item.title}</h4>
    <p>Loaded from history. The original execution results are displayed in the canvas.</p>
    <p style="font-family:'JetBrains Mono', monospace; font-size:12px; color:var(--text-secondary); margin-top:8px;">
      Status: <b>${item.status.toUpperCase()}</b><br>
      Total Spent: ${item.totalSpent.toLocaleString()} ⚡
    </p>
  `, 'system', true);
}

function renderStaticResultCard(r) {
  const s = r.skill || 'unknown';
  const success = r.worker_status === 'ok';
  const commission = Math.round((r.quoted_price_sats || 0) * 0.1);
  const toAgent = (r.quoted_price_sats || 0) - commission;
  
  let resultBody = '';
  if (success) {
    if (s === 'voice_generator') {
      resultBody = `<audio controls style="width:100%; height:32px; border-radius:16px;"><source src="${r.worker_result}" type="audio/mpeg"></audio>`;
    } else if (s === 'video_generator') {
      resultBody = `<video controls style="width:100%; border-radius:12px; box-shadow:0 4px 12px rgba(0,0,0,0.1);"><source src="${r.worker_result}" type="video/mp4"></video>`;
    } else if (s === 'image_generator') {
      resultBody = `<img src="${r.worker_result}" style="width:100%; border-radius:12px; box-shadow:0 8px 24px rgba(0,0,0,0.12); cursor:zoom-in;">`;
    } else {
      const safeText = String(r.worker_result).replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/\n/g, '<br>');
      resultBody = `<div style="font-size:14px; line-height:1.6; color:var(--text-main); background:var(--bg-secondary); padding:12px; border-radius:12px; border:1px solid var(--border);">${safeText}</div>`;
    }
  } else {
    resultBody = `<div style="color:var(--red); font-size:13px;">Error: ${r.error || 'Execution failed'}</div>`;
  }

  return `
    <div class="exec-card" style="width: 100%; max-width: 800px; border: 1px solid var(--border); border-radius: 16px; background: var(--bg-card); margin-bottom:16px;">
      <div class="exec-card-header" style="padding: 16px; border-bottom: 1px solid var(--border); display: flex; justify-content: space-between; align-items: center; background: var(--bg-secondary);">
        <span class="exec-title" style="font-weight: 700; color: var(--text-main);">${s.toUpperCase()}</span>
        <span class="exec-status" style="font-size: 12px; font-weight:700; color:${success ? 'var(--green)' : 'var(--red)'};">${success ? 'COMPLETED' : 'FAILED'}</span>
      </div>
      
      <div class="local-money-flow" style="padding: 20px; border-bottom: 1px solid var(--border); background: #fcfcfc;">
        <div style="display:flex; justify-content:space-between; align-items:center; position:relative; max-width: 600px; margin: 0 auto;">
          <div class="flow-node" style="text-align:center;">
            <div style="font-size:20px;">👤</div>
            <div style="font-size:9px; font-weight:700; color:var(--text-muted);">USER</div>
          </div>
          <div class="flow-path" style="flex:1; height:2px; background:var(--border); margin:0 8px; position:relative;">
            <div class="path-status-top" style="position:absolute; top:-25px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;">${success ? '✅' : '❌'}</div>
            <div class="path-status-bottom" style="position:absolute; top:10px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap; font-family:'JetBrains Mono'; font-weight:700; color:var(--text-muted);">${r.quoted_price_sats || 0} ⚡</div>
            <div class="path-fill" style="position:absolute; top:0; left:0; width:100%; height:100%; background:${success ? 'var(--green)' : 'var(--red)'};"></div>
          </div>
          <div class="flow-node" style="text-align:center;">
            <div style="margin-bottom: 2px;">
              <svg width="20" height="18" viewBox="0 0 28 26" fill="none" xmlns="http://www.w3.org/2000/svg">
                <rect x="0" y="0" width="17" height="17" rx="4" fill="#2C3E50" />
                <circle cx="5.5" cy="6" r="1.4" fill="white" />
                <circle cx="11.5" cy="6" r="1.4" fill="white" />
                <rect x="11" y="9" width="17" height="17" rx="4" fill="#7B9E9E" />
                <circle cx="16.5" cy="15" r="1.4" fill="white" />
                <circle cx="22.5" cy="15" r="1.4" fill="white" />
              </svg>
            </div>
            <div style="font-size:9px; font-weight:700; color:var(--text-muted);">HUB</div>
          </div>
          <div class="flow-path" style="flex:1; height:2px; background:var(--border); margin:0 8px; position:relative;">
            <div class="path-status-top" style="position:absolute; top:-25px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap;">${success ? '✅' : '❌'}</div>
            <div class="path-status-bottom" style="position:absolute; top:10px; left:50%; transform:translateX(-50%); font-size:11px; white-space:nowrap; font-family:'JetBrains Mono'; font-weight:700; color:var(--text-muted);">${toAgent} ⚡</div>
            <div class="path-fill" style="position:absolute; top:0; left:0; width:100%; height:100%; background:${success ? 'var(--green)' : 'var(--red)'};"></div>
          </div>
          <div class="flow-node" style="text-align:center;">
            <div class="agent-icon" style="font-size:20px;">🤖</div>
            <div class="agent-name" style="font-size:9px; font-weight:700; color:var(--text-muted); max-width: 60px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;">${r.agent_name || 'AGENT'}</div>
          </div>
        </div>
      </div>

      <div class="exec-body" style="padding: 16px;">
        <div class="exec-details" style="font-size: 13px; color: var(--text-secondary); margin-bottom: 12px;">
          <div style="display:flex; justify-content:space-between; align-items:center; font-size:12px; margin-bottom:8px;">
            <div style="color:var(--text-secondary);">Agent: <b style="color:var(--text-main);">${r.agent_name || 'Unknown'}</b></div>
            <div style="color:var(--text-muted); font-size:11px;">
              Earned: <span style="color:var(--morandi-accent); font-weight:700;">${toAgent}⚡</span> | 
              Fee: <span style="color:var(--text-muted);">${commission}⚡</span>
            </div>
          </div>
        </div>
        <div class="exec-output" style="display:block; border-top: 1px dashed var(--border); padding-top: 12px;">
          ${resultBody}
          ${r.payment_log && r.payment_log.length > 0 ? `
          <div style="display:flex; justify-content:flex-end; margin-top:12px;">
            <details style="border:none; position:relative;">
              <summary style="font-size:11px; font-weight:600; color:var(--morandi-accent); cursor:pointer; list-style:none;">
                <span style="border-bottom:1px dashed var(--morandi-accent);">View MDK Logs</span>
              </summary>
              <div style="position:absolute; right:0; bottom:20px; width:300px; z-index:100; background:#1e1e1e; padding:12px; border-radius:8px; font-family:'JetBrains Mono',monospace; font-size:10px; color:#d4d4d4; box-shadow:0 10px 30px rgba(0,0,0,0.5); border:1px solid #444;">
                <div style="display:flex; justify-content:space-between; margin-bottom:8px; border-bottom:1px solid #333; padding-bottom:4px;">
                  <span>MDK Wallet Execution Log</span>
                  <span style="cursor:pointer;" onclick="this.parentElement.parentElement.parentElement.removeAttribute('open')">✕</span>
                </div>
                <div style="max-height:200px; overflow-y:auto;">
                  <pre style="margin:0; white-space:pre-wrap;">${r.payment_log.map(log => String(log).replace(/</g, '&lt;').replace(/>/g, '&gt;')).join('\n\n')}</pre>
                </div>
              </div>
            </details>
          </div>
          ` : ''}
        </div>
      </div>
    </div>
  `;
}

function setRating(skill, count) {
  const container = document.getElementById(`rating-${skill}`);
  if (!container) return;
  const stars = container.querySelectorAll('.star');
  stars.forEach((s, idx) => {
    if (idx < count) s.classList.add('active');
    else s.classList.remove('active');
  });
  console.log(`[Rating] Skill ${skill} rated ${count} stars.`);
}

async function animateSats(from, to, amount, success = true, skill) {
  const suffix = `-${skill}`;
  const coinId = from === 'user' ? `sats-coin-1${suffix}` : `sats-coin-2${suffix}`;
  const pathIdx = from === 'user' ? 1 : 2;
  
  const coin = document.getElementById(coinId);
  const fill = document.getElementById(`path-${pathIdx}-fill${suffix}`);
  const statusTopEl = document.getElementById(`path-${pathIdx}-status-top${suffix}`);
  const statusBottomEl = document.getElementById(`path-${pathIdx}-status-bottom${suffix}`);
  
  if (!coin) return;
  
  // Reset & Show Price during movement (Bottom)
  fill.style.width = '0%';
  fill.style.background = success ? 'var(--green)' : 'var(--red)';
  
  statusTopEl.style.display = 'block';
  statusTopEl.innerHTML = ''; // Clear top during movement
  
  statusBottomEl.style.display = 'block';
  statusBottomEl.innerHTML = `<span style="font-family:'JetBrains Mono'; font-weight:700; color:var(--text-muted);">${amount} ⚡</span>`;
  
  coin.style.display = 'block';
  coin.style.left = '0%';
  
  await sleep(10);
  coin.style.left = '100%';
  fill.style.width = '100%';
  
  await sleep(800);
  coin.style.display = 'none';
  
  // Final state: Emoji (Top) & Amount (Bottom)
  statusTopEl.innerHTML = `<span style="font-size:12px;">${success ? '✅' : '❌'}</span>`;
  statusBottomEl.innerHTML = `<span style="font-family:'JetBrains Mono'; font-weight:700; color:${success ? 'var(--green)' : 'var(--red)'};">${amount} ⚡</span>`;
}

// ─── Main Tabs ───
function switchMainTab(tabId) {
  document.querySelectorAll('.tab-pane').forEach(el => el.style.display = 'none');
  const targetTab = document.getElementById(`tab-${tabId}`);
  if (targetTab) targetTab.style.display = 'block';
  
  // Highlight active nav item
  document.querySelectorAll('.nav-btn').forEach(btn => {
    const txt = btn.textContent.trim().toLowerCase();
    const isMatch = (txt === tabId) || 
                    (tabId === 'abot' && txt === 'a-bot') ||
                    (tabId === 'market' && txt === 'a-hub') ||
                    (tabId === 'wallet' && btn.title === 'L402 Wallet') ||
                    (tabId === 'profile' && btn.title === 'Personal Center');
                    
    if (isMatch) btn.classList.add('active');
    else btn.classList.remove('active');
  });

  if (tabId === 'market') {
    loadAgents();
    renderHumanExperts();
    renderMerchants();
  }
  if (tabId === 'wallet') updateWalletUI();
}

function switchProfileView(viewId) {
  document.querySelectorAll('.profile-view').forEach(el => el.style.display = 'none');
  document.getElementById(`profile-view-${viewId}`).style.display = 'block';
  
  document.querySelectorAll('.sub-nav-btn').forEach(btn => {
    if (btn.textContent.toLowerCase().includes(viewId)) btn.classList.add('active');
    else btn.classList.remove('active');
  });
}
function switchMarketSubTab(mode) {
  document.getElementById('market-view-virtual').style.display = mode === 'virtual' ? 'block' : 'none';
  document.getElementById('market-view-human').style.display = mode === 'human' ? 'block' : 'none';
  document.getElementById('market-view-merchants').style.display = mode === 'merchants' ? 'block' : 'none';
  
  document.getElementById('market-tab-virtual').classList.toggle('active', mode === 'virtual');
  document.getElementById('market-tab-human').classList.toggle('active', mode === 'human');
  document.getElementById('market-tab-merchants').classList.toggle('active', mode === 'merchants');
}

function renderHumanExperts() {
  const grid = document.getElementById('humanExpertsGrid');
  if (!grid) return;
  const experts = [
    { name: 'Elena Petrova', role: 'Artist', avatar: '🧑‍🎨', rate: 15000, desc: 'Digital illustrator specializing in cyberpunk aesthetics.' },
    { name: 'Markus Weber', role: 'Designer', avatar: '👩‍💻', rate: 12000, desc: 'UI/UX expert for Web3 and Fintech applications.' },
    { name: 'Sarah Jenkins', role: 'Voice Actor', avatar: '🗣️', rate: 8000, desc: 'Premium voice-over for podcasts and video scripts.' }
  ];
  grid.innerHTML = experts.map(e => `
    <div class="card" style="padding:24px; display:flex; align-items:center; gap:20px;">
      <div style="font-size:48px;">${e.avatar}</div>
      <div style="flex:1;">
        <h3 style="font-size:18px; margin-bottom:4px;">${e.name}</h3>
        <div style="font-size:13px; color:var(--morandi-accent); font-weight:600; margin-bottom:8px;">${e.role}</div>
        <p style="font-size:13px; color:var(--text-secondary); margin-bottom:12px;">${e.desc}</p>
        <div style="font-family:'JetBrains Mono', monospace; font-weight:700;">${e.rate} ⚡ / hr</div>
      </div>
    </div>
  `).join('');
}

function renderMerchants() {
  const grid = document.getElementById('merchantsGrid');
  if (!grid) return;
  const stores = [
    { name: 'Sats Coffee', type: 'Coffee Shop', icon: '☕', price: 800, desc: 'Fresh roasted coffee delivered to your office.' },
    { name: 'BiteSize', type: 'Snack Shop', icon: '🍘', price: 1200, desc: 'Organic snacks and treats for high-performance teams.' },
    { name: 'Lightning Ramen', type: 'Ramen Delivery', icon: '🍜', price: 2500, desc: 'Hot, authentic ramen delivered in under 20 mins.' }
  ];
  grid.innerHTML = stores.map(s => `
    <div class="card storefront-card" style="padding:0; overflow:hidden; border:none; box-shadow: 0 4px 20px rgba(0,0,0,0.05);">
      <div style="height:120px; background:var(--bg-secondary); display:flex; align-items:center; justify-content:center; font-size:64px;">
        ${s.icon}
      </div>
      <div style="padding:20px;">
        <h3 style="font-size:17px; margin-bottom:4px;">${s.name}</h3>
        <div style="font-size:12px; color:var(--text-muted); margin-bottom:12px;">${s.type}</div>
        <p style="font-size:13px; color:var(--text-secondary); margin-bottom:16px; height:40px; overflow:hidden;">${s.desc}</p>
        <div style="display:flex; justify-content:space-between; align-items:center;">
          <div style="font-family:'JetBrains Mono', monospace; font-weight:700;">${s.price} ⚡</div>
          <button class="btn btn-primary" style="padding: 6px 12px; font-size:12px;" onclick="alert('Order placed via LN!')">Order Now</button>
        </div>
      </div>
    </div>
  `).join('');
}

function switchDashMode(mode) {
  document.getElementById('view-consumer').style.display = mode === 'consumer' ? 'block' : 'none';
  document.getElementById('view-provider').style.display = mode === 'provider' ? 'block' : 'none';
  
  const cBtn = document.getElementById('dash-btn-consumer');
  const pBtn = document.getElementById('dash-btn-provider');
  
  if (cBtn && pBtn) {
    cBtn.className = mode === 'consumer' ? 'btn btn-primary' : 'btn btn-ghost';
    pBtn.className = mode === 'provider' ? 'btn btn-primary' : 'btn btn-ghost';
  }
}

// ─── Home Cover Interactions ───
window.expandSuggestions = function() {
  const suggestions = document.getElementById('homeSuggestions');
  if (suggestions) {
    suggestions.classList.add('expanded');
  }
};

// ─── API Tabs ───
window.switchApiTab = function(tabName) {
  document.querySelectorAll('.api-tab').forEach(t => t.classList.remove('active'));
  document.querySelectorAll('.api-content').forEach(c => c.style.display = 'none');
  document.querySelector(`.api-tab[onclick="switchApiTab('${tabName}')"]`).classList.add('active');
  document.getElementById(`api-${tabName}`).style.display = 'block';
};

/**
 * SchemaSense AI — Agent Chat Page Logic
 * Handles schema display, chat messages, and AI query API calls.
 */

let sessionId = null;
let dbType = null;
let dbName = null;
let schema = null;

// ─── Init ─────────────────────────────────────────────────
window.addEventListener('DOMContentLoaded', () => {
    sessionId = sessionStorage.getItem('session_id');
    dbType = sessionStorage.getItem('db_type');
    dbName = sessionStorage.getItem('db_name');
    const schemaRaw = sessionStorage.getItem('schema');

    if (!sessionId) {
        // No session — redirect back to connect page
        window.location.href = '/';
        return;
    }

    schema = schemaRaw ? JSON.parse(schemaRaw) : null;
    initSidebar();
    if (schema) renderSchemaTree(schema);
    document.getElementById('chat-input').focus();
});

function initSidebar() {
    const icons = { mongodb: '🍃', mysql: '🐬', postgresql: '🐘', sqlserver: '🪟', sqlite: '📂' };
    const icon = icons[dbType?.toLowerCase()] || '🔌';
    document.getElementById('sidebar-db-icon').textContent = icon;
    document.getElementById('sidebar-db-type').textContent = dbType || '—';
    document.getElementById('sidebar-db-name').textContent = dbName || '—';
    document.getElementById('conn-status-dot').className = 'w-2.5 h-2.5 rounded-full bg-green-400 animate-pulse-slow';
    document.getElementById('session-display').textContent = `Session: ${sessionId?.slice(0, 8)}...`;
}

function renderSchemaTree(schemaData) {
    const tables = schemaData.tables || [];
    document.getElementById('table-count').textContent = `${tables.length} table${tables.length !== 1 ? 's' : ''}`;

    const tree = document.getElementById('schema-tree');
    if (!tables.length) {
        tree.innerHTML = '<p class="text-center text-gray-600 text-sm py-8">No tables found</p>';
        return;
    }

    tree.innerHTML = tables.map(table => {
        const cols = table.columns || table.fields || [];
        const count = table.row_count ?? table.document_count ?? null;
        const countBadge = count !== null ? `<span class="text-xs text-gray-600 ml-auto">${count.toLocaleString()}</span>` : '';
        const columnsHTML = cols.map(col => {
            const keyBadge = col.key === 'PK' ? '<span class="text-yellow-500 text-[10px] ml-1">PK</span>' : '';
            return `<div class="flex items-center gap-2 px-3 py-1 text-xs text-gray-500 hover:text-gray-300 transition-colors">
                <span class="text-gray-700">│</span>
                <span class="text-indigo-400/70">${col.name}</span>
                ${keyBadge}
                <span class="text-gray-600 ml-auto font-mono text-[10px]">${col.type}</span>
            </div>`;
        }).join('');

        return `
        <div class="rounded-xl overflow-hidden">
            <button onclick="toggleTable(this)"
                class="schema-tree-item w-full flex items-center gap-2 px-3 py-2 rounded-xl hover:bg-indigo-900/30 text-left transition-all group">
                <span class="text-indigo-400 text-xs transition-transform duration-200">▶</span>
                <span class="text-sm font-medium text-gray-200 truncate flex-1">${table.name}</span>
                ${countBadge}
            </button>
            <div class="hidden table-cols">
                ${columnsHTML}
                ${cols.length === 0 ? '<p class="px-6 py-1 text-xs text-gray-700">No columns</p>' : ''}
            </div>
        </div>`;
    }).join('');
}

function toggleTable(btn) {
    const cols = btn.nextElementSibling;
    const arrow = btn.querySelector('span');
    cols.classList.toggle('hidden');
    arrow.style.transform = cols.classList.contains('hidden') ? '' : 'rotate(90deg)';
}

// ─── Chat ─────────────────────────────────────────────────
async function sendMessage() {
    const input = document.getElementById('chat-input');
    const message = input.value.trim();
    if (!message || !sessionId) return;

    input.value = '';
    autoResize(input);

    appendMessage('user', message);
    showTyping(true);

    try {
        const res = await window.apiFetch('/api/agent/chat', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: { session_id: sessionId, message },
        });
        const data = await res.json();

        showTyping(false);

        if (data.success) {
            appendAIMessage(data);
        } else {
            let msg = data.error || data.detail || 'An error occurred.';
            if (typeof msg === 'object') {
                if (Array.isArray(msg)) {
                    msg = msg.map(e => `${e.loc?.join('.') || 'error'}: ${e.msg}`).join(', ');
                } else {
                    msg = JSON.stringify(msg);
                }
            }
            appendErrorMessage(msg);
        }
    } catch (err) {
        showTyping(false);
        appendErrorMessage(err.message);
    }
}


function appendMessage(role, content) {
    const msgs = document.getElementById('chat-messages');
    const isUser = role === 'user';
    const div = document.createElement('div');
    div.className = 'chat-message flex gap-4' + (isUser ? ' justify-end' : '');
    div.innerHTML = isUser
        ? `<div class="max-w-xl px-5 py-3.5 rounded-2xl rounded-tr-sm bg-indigo-600 text-white text-sm leading-relaxed">${escapeHtml(content)}</div>
           <div class="w-8 h-8 rounded-lg bg-gray-700 flex items-center justify-center text-sm flex-shrink-0 mt-1">👤</div>`
        : `<div class="w-8 h-8 rounded-lg bg-gradient-to-br from-indigo-600 to-purple-600 flex items-center justify-center text-sm flex-shrink-0 mt-1">🤖</div>
           <div class="glass rounded-2xl rounded-tl-sm px-5 py-4 max-w-3xl text-sm text-gray-200 leading-relaxed">${content}</div>`;
    msgs.appendChild(div);
    msgs.scrollTop = msgs.scrollHeight;
}

function appendAIMessage(data) {
    const parts = [];

    if (data.generated_query) {
        const lang = data.query_type === 'mongodb' ? 'json' : 'sql';
        parts.push(`<div class="mb-3">
            <p class="text-xs font-semibold text-indigo-400 uppercase tracking-wider mb-2">Generated Query</p>
            <pre><code class="language-${lang} rounded-xl">${escapeHtml(data.generated_query)}</code></pre>
        </div>`);
    }

    if (data.explanation) {
        parts.push(`<p class="text-gray-300 text-sm mb-3"><span class="text-indigo-400 font-semibold">💡 </span>${escapeHtml(data.explanation)}</p>`);
    }

    if (data.result && data.result.row_count > 0) {
        parts.push(buildResultTable(data.result));
    }

    if (data.query_type === 'general' && !data.generated_query) {
        parts.push(`<p class="text-gray-200">${escapeHtml(data.ai_response)}</p>`);
    }

    if (data.error && !data.generated_query) {
        parts.push(`<p class="text-red-400 text-sm">❌ ${escapeHtml(data.error)}</p>`);
    }

    appendMessage('assistant', parts.join(''));
    // Re-run highlight.js on new code blocks
    document.querySelectorAll('pre code:not(.hljs)').forEach(el => hljs.highlightElement(el));
}

function buildResultTable(result) {
    if (!result.columns.length) return '';
    const headers = result.columns.map(c => `<th class="px-3 py-2 text-left text-xs font-semibold text-indigo-400 whitespace-nowrap">${escapeHtml(String(c))}</th>`).join('');
    const rows = result.rows.slice(0, 50).map(row =>
        `<tr class="border-t border-indigo-900/20 hover:bg-white/3 transition-colors">
            ${row.map(cell => `<td class="px-3 py-2 text-xs text-gray-300 whitespace-nowrap max-w-xs truncate">${escapeHtml(String(cell ?? ''))}</td>`).join('')}
        </tr>`
    ).join('');
    const note = result.row_count > 50 ? `<p class="text-xs text-gray-600 mt-2">Showing 50 of ${result.row_count} rows</p>` : '';
    return `
    <div class="mt-3">
        <p class="text-xs font-semibold text-indigo-400 uppercase tracking-wider mb-2">Results (${result.row_count} row${result.row_count !== 1 ? 's' : ''})</p>
        <div class="overflow-x-auto rounded-xl border border-indigo-900/30">
            <table class="result-table min-w-full">
                <thead class="bg-surface-700"><tr>${headers}</tr></thead>
                <tbody>${rows}</tbody>
            </table>
        </div>
        ${note}
    </div>`;
}

function appendErrorMessage(msg) {
    appendMessage('assistant',
        `<div class="flex items-start gap-2 text-red-300 text-sm">
            <span class="text-lg">❌</span>
            <span>${escapeHtml(msg)}</span>
        </div>`
    );
}

function showTyping(show) {
    document.getElementById('typing-indicator').classList.toggle('hidden', !show);
    const msgs = document.getElementById('chat-messages');
    msgs.scrollTop = msgs.scrollHeight;
}

function clearChat() {
    const msgs = document.getElementById('chat-messages');
    // Keep only the welcome message
    const welcome = document.getElementById('welcome-msg');
    msgs.innerHTML = '';
    if (welcome) msgs.appendChild(welcome);
}

function insertPrompt(text) {
    const input = document.getElementById('chat-input');
    input.value = text;
    input.focus();
    autoResize(input);
}

async function disconnectDB() {
    if (!sessionId) return;
    try {
        await window.apiFetch('/api/disconnect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: { session_id: sessionId },
        });
    } catch (_) { }
    sessionStorage.clear();
    window.location.href = '/';
}

// ─── UI helpers ───────────────────────────────────────────
function handleKeyDown(e) {
    if (e.key === 'Enter' && !e.shiftKey) {
        e.preventDefault();
        sendMessage();
    }
}

function autoResize(el) {
    el.style.height = 'auto';
    el.style.height = Math.min(el.scrollHeight, 128) + 'px';
}

function escapeHtml(str) {
    const div = document.createElement('div');
    div.appendChild(document.createTextNode(str));
    return div.innerHTML;
}

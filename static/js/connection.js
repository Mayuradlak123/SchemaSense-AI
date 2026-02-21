/**
 * SchemaSense AI — Connection Page Logic
 * Handles DB type selection, dynamic form rendering, and connect API call.
 */

const DB_CONFIGS = {
    mongodb: {
        label: 'MongoDB',
        icon: '🍃',
        fields: [
            { id: 'uri', label: 'Connection URI', type: 'text', placeholder: 'mongodb+srv://user:pass@cluster.mongodb.net/', full: true },
            { id: 'database', label: 'Database Name', type: 'text', placeholder: 'my_database' },
        ]
    },
    mysql: {
        label: 'MySQL',
        icon: '🐬',
        fields: [
            { id: 'host', label: 'Host', type: 'text', placeholder: 'localhost' },
            { id: 'port', label: 'Port', type: 'number', placeholder: '3306' },
            { id: 'database', label: 'Database', type: 'text', placeholder: 'my_db' },
            { id: 'username', label: 'Username', type: 'text', placeholder: 'root' },
            { id: 'password', label: 'Password', type: 'password', placeholder: '••••••••' },
        ]
    },
    postgresql: {
        label: 'PostgreSQL',
        icon: '🐘',
        fields: [
            { id: 'host', label: 'Host', type: 'text', placeholder: 'localhost' },
            { id: 'port', label: 'Port', type: 'number', placeholder: '5432' },
            { id: 'database', label: 'Database', type: 'text', placeholder: 'my_db' },
            { id: 'username', label: 'Username', type: 'text', placeholder: 'postgres' },
            { id: 'password', label: 'Password', type: 'password', placeholder: '••••••••' },
        ]
    },
    sqlserver: {
        label: 'SQL Server',
        icon: '🪟',
        fields: [
            { id: 'host', label: 'Host / Server', type: 'text', placeholder: 'localhost' },
            { id: 'port', label: 'Port', type: 'number', placeholder: '1433' },
            { id: 'database', label: 'Database', type: 'text', placeholder: 'my_db' },
            { id: 'username', label: 'Username', type: 'text', placeholder: 'sa' },
            { id: 'password', label: 'Password', type: 'password', placeholder: '••••••••' },
            { id: 'driver', label: 'ODBC Driver', type: 'text', placeholder: 'ODBC Driver 17 for SQL Server' },
        ]
    },
    sqlite: {
        label: 'SQLite',
        icon: '📂',
        fields: [
            { id: 'filepath', label: 'File Path', type: 'text', placeholder: './my_database.db or :memory:', full: true },
        ]
    }
};

let selectedDB = null;

function selectDB(type) {
    selectedDB = type;
    const config = DB_CONFIGS[type];

    // Update card styles
    document.querySelectorAll('.db-card').forEach(card => {
        card.classList.remove('border-indigo-500', 'bg-indigo-900/20', 'glow-sm');
        card.classList.add('border-transparent');
    });
    const activeCard = document.getElementById(`btn-${type}`);
    activeCard.classList.remove('border-transparent');
    activeCard.classList.add('border-indigo-500', 'bg-indigo-900/20', 'glow-sm');

    // Show form
    const container = document.getElementById('connection-form-container');
    container.classList.remove('hidden');
    container.classList.add('animate-slide-up');

    // Set icons & title
    document.getElementById('form-db-icon').textContent = config.icon;
    document.getElementById('form-db-title').textContent = `${config.label} Connection`;

    // Render fields
    const fieldsEl = document.getElementById('form-fields');
    fieldsEl.innerHTML = config.fields.map(f => {
        const span = f.full ? 'md:col-span-2' : '';
        return `
        <div class="${span}">
            <label for="field-${f.id}" class="block text-sm font-medium text-gray-400 mb-1.5">${f.label}</label>
            <input id="field-${f.id}" name="${f.id}" type="${f.type}"
                placeholder="${f.placeholder}"
                class="w-full bg-surface-700 border border-indigo-900/40 focus:border-indigo-500/60 rounded-xl px-4 py-3 text-gray-200 placeholder-gray-600 outline-none transition-colors text-sm"
                ${f.type === 'number' ? `value="${f.placeholder}"` : ''} />
        </div>`;
    }).join('');

    // Scroll to form
    container.scrollIntoView({ behavior: 'smooth', block: 'nearest' });

    // Hide error
    document.getElementById('error-msg').classList.add('hidden');
}

async function handleConnect(e) {
    e.preventDefault();
    if (!selectedDB) return;

    const config = DB_CONFIGS[selectedDB];
    const credentials = {};

    // Collect form values
    config.fields.forEach(f => {
        const el = document.getElementById(`field-${f.id}`);
        if (el) {
            credentials[f.id] = f.type === 'number' ? parseInt(el.value, 10) || el.value : el.value.trim();
        }
    });

    // Show spinner
    setLoading(true);
    document.getElementById('error-msg').classList.add('hidden');

    try {
        const res = await window.apiFetch('/api/connect', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: { db_type: selectedDB, credentials }, // apiFetch handles stringifying and encrypting objects
        });

        const data = await res.json();
        console.log('Connection Response Data:', data);

        if (!res.ok) {
            throw new Error(data.detail || 'Connection failed');
        }

        if (data.success) {
            // Store session info in sessionStorage
            sessionStorage.setItem('session_id', data.session_id);
            sessionStorage.setItem('db_type', data.db_type);
            sessionStorage.setItem('db_name', data.database);
            sessionStorage.setItem('schema', JSON.stringify(data.schema));

            // Redirect to agent page
            window.location.href = '/agent';
        } else {
            // Robust error extraction
            let msg = data.message || data.detail || 'Unknown error';
            if (typeof msg === 'object') msg = JSON.stringify(msg);
            throw new Error(msg);
        }

    } catch (err) {
        let displayMsg = err.message;
        try {
            const parsed = JSON.parse(err.message);
            if (Array.isArray(parsed)) {
                displayMsg = parsed.map(e => `${e.loc.join('.')}: ${e.msg}`).join(', ');
            } else if (typeof parsed === 'object') {
                displayMsg = parsed.msg || parsed.message || JSON.stringify(parsed);
            }
        } catch (e) { }

        document.getElementById('error-text').textContent = displayMsg;
        document.getElementById('error-msg').classList.remove('hidden');
    } finally {
        setLoading(false);
    }
}


function setLoading(loading) {
    const btn = document.getElementById('connect-btn');
    const text = document.getElementById('btn-text');
    const spinner = document.getElementById('btn-spinner');
    btn.disabled = loading;
    btn.classList.toggle('opacity-60', loading);
    text.textContent = loading ? 'Connecting...' : '🔌 Connect & Analyze Schema';
    spinner.classList.toggle('hidden', !loading);
}


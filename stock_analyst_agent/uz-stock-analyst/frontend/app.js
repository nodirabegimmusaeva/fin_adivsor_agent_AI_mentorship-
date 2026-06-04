const API_BASE = 'http://localhost:8000/api/v1';

// Load watchlist on startup
async function loadWatchlist() {
	try {
		const response = await fetch(`${API_BASE}/watchlist`);
		if (!response.ok) throw new Error('Network response was not ok');
		const watchlist = await response.json();

		const container = document.getElementById('watchlist-container');
		if (!watchlist || watchlist.length === 0) {
			container.innerHTML = '<p>No recommendations yet. Run scraper first.</p>';
			return;
		}

		container.innerHTML = watchlist
			.map(
				(item) => `
            <div class="watchlist-item" onclick="analyzeTicker('${item.ticker}')">
                <div class="ticker">${item.ticker}</div>
                <div class="signal">${item.signal} - ${item.reason}</div>
                <div class="volume">Volume: ${(item.volume / 1e9).toFixed(2)}B UZS</div>
            </div>
        `,
			)
			.join('');
	} catch (error) {
		console.error('Error loading watchlist:', error);
		document.getElementById('watchlist-container').innerHTML =
			'<p>Error loading watchlist. Is backend running?</p>';
	}
}

// Analyze a specific ticker
async function analyzeTicker(ticker) {
	document.getElementById('ticker-input').value = ticker;
	const question =
		document.getElementById('question-input').value ||
		'Analyze this company and give recommendation';
	await sendMessage();
}

// Send message to AI
async function sendMessage() {
	const ticker = document.getElementById('ticker-input').value.trim();
	const question = document.getElementById('question-input').value.trim();

	if (!ticker) {
		addMessage(
			'Please enter a ticker symbol (e.g., HMKB, UZNF, KASU)',
			'system',
		);
		return;
	}

	if (!question) {
		addMessage('Please enter your question', 'system');
		return;
	}

	// Add user message to chat
	addMessage(`${ticker}: ${question}`, 'user');

	// Clear input
	document.getElementById('question-input').value = '';

	// Show loading
	const loadingMsg = addMessage(
		'🤔 Analyzing... <div class="loading"></div>',
		'assistant',
		true,
	);

	try {
		const response = await fetch(`${API_BASE}/analyze`, {
			method: 'POST',
			headers: { 'Content-Type': 'application/json' },
			body: JSON.stringify({
				ticker: ticker.toUpperCase(),
				question: question,
			}),
		});

		const data = await response.json();

		// Remove loading message
		loadingMsg.remove();

		// Add analysis to chat
		addMessage(formatAnalysis(data), 'assistant');
	} catch (error) {
		loadingMsg.remove();
		addMessage(
			'❌ Error connecting to AI service. Make sure backend is running.',
			'system',
		);
		console.error('Error:', error);
	}
}

// Add message to chat
function addMessage(content, type, isHTML = false) {
	const chatContainer = document.getElementById('chat-messages');
	const messageDiv = document.createElement('div');
	messageDiv.className = `message ${type}`;

	if (isHTML) {
		messageDiv.innerHTML = content;
	} else {
		messageDiv.textContent = content;
	}

	chatContainer.appendChild(messageDiv);
	chatContainer.scrollTop = chatContainer.scrollHeight;
	return messageDiv;
}

// Format AI analysis for display
function formatAnalysis(data) {
	let html = `<strong>📊 Analysis for ${data.ticker}</strong><br><br>`;
	html += data.analysis.replace(/\n/g, '<br>');

	if (data.metrics && data.metrics.deal_count) {
		html += `<br><br><small>📈 Metrics: ${data.metrics.deal_count} deals, `;
		html += `${(data.metrics.volume / 1e9).toFixed(2)}B UZS volume, `;
		html += `Trend: ${data.metrics.trend}</small>`;
	}

	return html;
}

// Handle enter key
function handleKeyPress(event) {
	if (event.key === 'Enter') {
		sendMessage();
	}
}

// Initialize
loadWatchlist();

// Refresh watchlist every 5 minutes
setInterval(loadWatchlist, 300000);

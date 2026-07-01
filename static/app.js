const messages = document.querySelector('#messages');
const form = document.querySelector('#chat-form');
const input = document.querySelector('#message-input');
const button = document.querySelector('#send-button');
const statusDot = document.querySelector('#status-dot');
const statusLabel = document.querySelector('#status-label');
const statusDetail = document.querySelector('#status-detail');

const temperature = document.querySelector('#temperature');
const topP = document.querySelector('#top-p');
const maxTokens = document.querySelector('#max-tokens');

function addMessage(role, text) {
  const article = document.createElement('article');
  article.className = `message ${role}`;
  article.innerHTML = `
    <div class="avatar">${role === 'user' ? 'TU' : 'AI'}</div>
    <div class="bubble"></div>
  `;
  article.querySelector('.bubble').textContent = text;
  messages.appendChild(article);
  messages.scrollTop = messages.scrollHeight;
  return article;
}

function setLoading(isLoading) {
  button.disabled = isLoading;
  input.disabled = isLoading;
  button.textContent = isLoading ? 'Génération...' : 'Envoyer';
}

async function checkHealth() {
  try {
    const response = await fetch('/api/health');
    if (!response.ok) throw new Error('healthcheck failed');
    const data = await response.json();
    statusDot.className = 'dot ok';
    statusLabel.textContent = 'Backend opérationnel';
    statusDetail.textContent = `Mode ${data.backend}`;
  } catch (error) {
    statusDot.className = 'dot error';
    statusLabel.textContent = 'Backend non joignable';
    statusDetail.textContent = 'Vérifie le serveur FastAPI';
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const message = input.value.trim();
  if (!message) return;

  addMessage('user', message);
  input.value = '';
  setLoading(true);
  const pending = addMessage('assistant', 'Réponse en cours...');
  const bubble = pending.querySelector('.bubble');

  try {
    const response = await fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        message,
        temperature: Number(temperature.value),
        top_p: Number(topP.value),
        max_tokens: Number(maxTokens.value),
      }),
    });

    const data = await response.json();
    if (!response.ok) {
      throw new Error(data.detail || 'Erreur API');
    }
    bubble.textContent = data.answer;
    statusDetail.textContent = `Mode ${data.backend} · Modèle ${data.model}`;
  } catch (error) {
    bubble.textContent = `Erreur : ${error.message}`;
  } finally {
    setLoading(false);
    input.focus();
  }
});

input.addEventListener('keydown', (event) => {
  if (event.key === 'Enter' && !event.shiftKey) {
    event.preventDefault();
    form.requestSubmit();
  }
});

checkHealth();

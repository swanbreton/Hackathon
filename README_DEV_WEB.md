# Partie DEV WEB — Interface chat TechCorp

## Choix réalisé

La partie DEV WEB fournit une interface web professionnelle pour interagir avec le modèle Phi-3.5-Financial en temps réel.

L'interface est composée de deux éléments :

- un frontend HTML/CSS/JavaScript situé dans `web_app/static/` ;
- un backend FastAPI situé dans `web_app/backend.py`.

Le navigateur ne contacte pas directement Ollama ou Triton. Il appelle `/api/chat` sur le backend FastAPI. Ce backend sert de proxy et permet de changer facilement de serveur d'inférence avec une variable d'environnement.

## Backends compatibles

Trois modes sont prévus :

- `ollama` : utilise `http://localhost:11434/api/chat` ;
- `triton` : utilise `http://localhost:8000/v2/models/phi35_financial/infer` ;
- `custom` : utilise une API maison compatible JSON.

Le mode recommandé pour une démonstration rapide est `ollama`, car il est plus simple à lancer pendant le challenge.

## Lancement de l'interface

Depuis la racine du projet :

```bash
cd web_app
python -m venv .venv
source .venv/bin/activate  # Windows : .venv\Scripts\activate
pip install -r requirements-web.txt
cp .env.example .env
uvicorn backend:app --host 0.0.0.0 --port 3000 --reload
```

L'interface est ensuite disponible sur :

```text
http://localhost:3000
```

## Lancement avec Ollama

Côté INFRA, Ollama doit être lancé et le modèle doit être disponible.

Exemple :

```bash
ollama serve
cd ollama_server
ollama create phi35-financial -f Modelfile
```

Dans `web_app/.env` :

```env
INFERENCE_BACKEND=ollama
OLLAMA_URL=http://localhost:11434
OLLAMA_MODEL=phi35-financial
```

## Lancement avec Triton

Si l'équipe INFRA choisit Triton, lancer le serveur Triton avec le `model_repository` fourni.

Dans `web_app/.env` :

```env
INFERENCE_BACKEND=triton
TRITON_URL=http://localhost:8000
TRITON_MODEL=phi35_financial
```

Le frontend reste identique. Seul le backend d'inférence change.

## Fonctionnalités livrées

- Interface chat responsive.
- Affichage des messages utilisateur et assistant.
- Connexion à l'API d'inférence via `/api/chat`.
- Healthcheck `/api/health` pour vérifier le backend actif.
- Paramètres d'inférence modifiables depuis l'interface : température, top-p, max tokens.
- Gestion des erreurs si Ollama, Triton ou l'API maison ne répond pas.

## Tests rapides

Vérifier le backend :

```bash
curl http://localhost:3000/api/health
```

Tester une question :

```bash
curl -X POST http://localhost:3000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"Explique la marge brute simplement","temperature":0.7,"top_p":0.9,"max_tokens":256}'
```

## Limites connues

- Le streaming token par token n'est pas activé pour garder une intégration simple et compatible Ollama/Triton.
- Le modèle médical expérimental n'est pas exposé dans cette interface, car il n'est pas destiné à la production.
- En mode Triton, le format exact de réponse dépend du backend Python configuré dans `model_repository/phi35_financial`.

## Livrable DEV WEB

Le livrable attendu est validé si :

1. le serveur FastAPI démarre sur le port `3000` ;
2. l'interface est accessible dans un navigateur ;
3. une question envoyée depuis l'interface appelle `/api/chat` ;
4. `/api/chat` transmet la demande au serveur d'inférence choisi ;
5. la réponse du modèle s'affiche dans la conversation.

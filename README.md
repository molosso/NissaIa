# NissaIA Microservices

Architecture microservices pour une application web de detection du SOPK basee sur votre maquette frontend, avec MongoDB comme base principale.

## Services

- `frontend-service`: integration HTML/CSS/JS et appels REST vers la gateway.
- `api-gateway`: point d'entree unique pour le frontend et futur mobile.
- `auth-service`: Django + DRF + MongoEngine pour inscription, connexion et JWT.
- `data-service`: Django + DRF + MongoEngine pour patientes, historiques et dashboard.
- `prediction-service`: FastAPI + PyMongo pour preprocessing, prediction SOPK et journalisation des predictions.
- `xai-service`: FastAPI + PyMongo pour explications et journalisation XAI.
- `recommendation-service`: FastAPI + PyMongo pour recommandations therapeutiques personnalisees.

## Demarrage

1. Copier `.env.example` vers `.env`.
2. Lancer `docker compose up --build`.
3. Ouvrir le frontend sur [http://localhost:3000](http://localhost:3000).
4. Utiliser la gateway sur [http://localhost:8080/docs](http://localhost:8080/docs).
5. MongoDB est expose sur `localhost:27017`.

## Flux principal

1. Le frontend appelle la `api-gateway`.
2. La gateway route `auth`, `patients`, `dashboard`.
3. `auth-service` gere la collection `users`.
4. `data-service` gere `patient_data` et `prediction_results`.
5. `prediction-service`, `xai-service` et `recommendation-service` conservent chacun leurs journaux techniques MongoDB.
6. La gateway orchestre prediction, explication XAI et recommandations therapeutiques avant d'historiser l'analyse.



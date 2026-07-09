# Rapport Technique

## 1. Introduction

### 1.1 Contexte

L'application GynCycleCare est une plateforme web orientee sante feminine, plus precisement pour l'assistance au depistage du syndrome des ovaires polykystiques (SOPK / PCOS). Elle repose sur une architecture microservices composee d'un frontend web, d'une API Gateway, de plusieurs services backend specialises, et d'une base de donnees MongoDB.

Le systeme permet de gerer des profils medecins, des dossiers patientes, des analyses cliniques, des predictions assistees par intelligence artificielle, des explications interpretable de ces predictions, ainsi qu'un historique des traitements du flux de diagnostic.

### 1.2 Objectif

L'objectif des travaux recents etait double :

- stabiliser l'application existante en corrigeant les principaux bugs frontend, backend et MongoDB ;
- etendre l'architecture avec un nouveau microservice de recommandations therapeutiques personnalisees.

Cette evolution devait etre realisee sans casser la compatibilite des flux existants, tout en ameliorant la qualite globale du code et la lisibilite de l'application.

## 2. Architecture de l'application

### 2.1 Vue generale

L'application suit une architecture microservices ou chaque composant porte une responsabilite fonctionnelle precise :

- `frontend-service` : interface HTML/CSS/JavaScript pour les medecins ;
- `api-gateway` : point d'entree unique et couche d'orchestration ;
- `auth-service` : gestion des comptes medecins et authentification JWT ;
- `data-service` : gestion des patientes, des historiques et des soumissions d'analyse ;
- `prediction-service` : calcul de probabilite SOPK a partir des donnees ;
- `xai-service` : production d'explications interpretable des predictions ;
- `recommendation-service` : generation de recommandations therapeutiques personnalisees ;
- `mongo` : moteur NoSQL central.

### 2.2 Logique de communication

Le frontend n'appelle jamais directement les microservices internes. Toutes les requetes transitent par l'API Gateway. Ce choix apporte trois avantages :

- un contrat d'API unique pour le frontend ;
- une orchestration centralisee des appels inter-services ;
- une meilleure evolutivite pour de futurs clients, notamment mobile.

### 2.3 Flux principal

Le flux principal de prediction est le suivant :

1. le medecin selectionne une patiente et soumet des donnees biologiques ;
2. le frontend appelle `POST /api/predictions` via la gateway ;
3. la gateway appelle successivement :
   - le `prediction-service` pour calculer le score ;
   - le `xai-service` pour produire une explication locale ;
   - le `recommendation-service` pour proposer un plan therapeutique ;
   - le `data-service` pour historiser le resultat final ;
4. la reponse agregee est retournee au frontend ;
5. le dashboard et l'historique peuvent ensuite recharger la derniere analyse.

## 3. Technologies utilisees

### 3.1 Frontend

- HTML5
- CSS3
- JavaScript natif

Le frontend a ete conserve sans framework afin de respecter la maquette initiale et de minimiser la dette de migration.

### 3.2 Backend

- FastAPI pour la gateway, le service de prediction, le service XAI et le service de recommandation ;
- Django REST Framework pour les services `auth-service` et `data-service`.

Ce choix permet de combiner la robustesse structurelle de Django pour les services metier et la legerete de FastAPI pour les microservices techniques.

### 3.3 Base de donnees

- MongoDB comme base de donnees principale ;
- MongoEngine dans les services Django ;
- PyMongo dans les services FastAPI.

### 3.4 Conteneurisation

- Docker
- Docker Compose

L'orchestration locale repose sur `docker-compose.yml`, qui declare l'ensemble des services et leurs variables d'environnement.

## 4. Description des services

### 4.1 Frontend Service

Le `frontend-service` sert l'interface medecin. Il gere :

- l'authentification ;
- le tableau de bord ;
- la creation d'une patiente ;
- la soumission d'analyse ;
- l'affichage des resultats ;
- le profil medecin.

Le fichier principal `frontend-service/public/app.js` centralise la gestion d'etat, la navigation entre pages, les appels API, ainsi que le rendu des resultats.

### 4.2 API Gateway

La gateway joue un role essentiel :

- proxy REST vers les services internes ;
- gestion uniforme des erreurs inter-services ;
- propagation des headers d'authentification ;
- orchestration des appels prediction -> XAI -> recommandation -> historisation.

Elle simplifie fortement le frontend, qui n'a besoin que d'une API publique centralisee.

### 4.3 Auth Service

Le `auth-service` gere :

- inscription ;
- connexion ;
- consultation du profil ;
- mise a jour du profil ;
- suppression du profil ;
- rafraichissement des tokens JWT.

L'authentification est stateless. A chaque requete protegee, le JWT est decode puis l'utilisateur est relu en base MongoDB via un backend d'authentification custom.

### 4.4 Data Service

Le `data-service` est le service metier principal. Il gere :

- les documents patientes ;
- les resultats de prediction historises ;
- les soumissions d'analyse avec fichiers ;
- le dashboard ;
- l'historique medecin ;
- le nettoyage de donnees lors de la suppression d'un compte.

Il utilise MongoEngine pour representer les documents `PatientData`, `PredictionResult` et `AnalysisRequest`.

### 4.5 Prediction Service

Le `prediction-service` fournit l'endpoint `POST /predict`. Il :

- normalise les donnees numeriques ;
- calcule des biomarqueurs derives comme l'IMC, le ratio LH/FSH et le HOMA-IR ;
- applique un modele baseline de type logit ;
- produit une probabilite et un niveau de risque ;
- journalise l'evenement technique dans MongoDB.

### 4.6 XAI Service

Le `xai-service` transforme les contributions par variable en facteurs interpretable. Son objectif est d'expliquer la prediction et d'ameliorer la confiance du medecin dans l'outil.

### 4.7 Recommendation Service

Le nouveau `recommendation-service` introduit une couche therapeutique. Il recoit :

- le niveau de risque ;
- la probabilite SOPK ;
- les variables derivees ;
- le profil patiente ;
- les symptomes.

Il renvoie une liste structuree de recommandations organisees par :

- categorie ;
- titre ;
- details ;
- priorite.

La logique actuelle est volontairement rule-based pour garantir :

- un comportement deterministe ;
- une defense academique simple ;
- une future remplacabilite par un modele plus avance.

## 5. Corrections apportees

### 5.1 Corrections frontend

Plusieurs bugs frontend ont ete corriges :

- correction du flux "Analyser" qui ne reagissait pas correctement ;
- fiabilisation de la navigation entre pages ;
- suppression de la dependance fragile a `window.event` pour les onglets d'authentification ;
- normalisation plus propre des champs `select` ;
- support d'un affichage durable des recommandations therapeutiques lors de la relecture d'un ancien resultat.

### 5.2 Corrections backend

Les corrections backend majeures sont les suivantes :

- meilleure gestion des erreurs inter-services dans l'API Gateway ;
- verification explicite des parametres obligatoires (`doctor_id`, `patient_id`) ;
- validation de coherence entre `doctor_id` et `patient_id` lors de l'historisation ;
- ajout du support natif des recommandations therapeutiques dans l'historique.

### 5.3 Corrections MongoDB

Les ameliorations liees a MongoDB incluent :

- verification des connexions via `ping` dans les endpoints `/health` ;
- gestion explicite des erreurs d'ecriture PyMongo ;
- suppression propre des fichiers GridFS lors de la suppression d'une demande d'analyse ;
- conservation de schemas documentaires coherents entre services.

## 6. Fonctionnement de MongoDB

### 6.1 Choix NoSQL

MongoDB a ete retenu car les objets de l'application sont naturellement proches de documents JSON :

- comptes medecins ;
- dossiers patientes ;
- historiques d'analyse ;
- journaux techniques ;
- plans therapeutiques.

### 6.2 Repartition des collections

Les principales collections sont :

- `auth_db.users`
- `clinical_db.patient_data`
- `clinical_db.prediction_results`
- `clinical_db.analysis_requests`
- `prediction_db.prediction_events`
- `xai_db.explanation_events`
- `recommendation_db.recommendation_events`

### 6.3 Gestion des identifiants

L'application ne partage pas d'objets `ObjectId` natifs entre services au niveau des schemas publics. Les identifiants sont convertis en chaines pour :

- limiter le couplage entre services ;
- simplifier la communication JSON ;
- rendre le frontend independant des details MongoDB.

### 6.4 Validation avant insertion

La validation des donnees est principalement geree :

- par DRF serializers dans les services Django ;
- par Pydantic models dans les services FastAPI.

Ce choix permet de filtrer les donnees invalides avant creation effective du document MongoDB.

## 7. Ameliorations des APIs

### 7.1 Qualite des reponses

Les APIs ont ete harmonisees pour retourner :

- des codes HTTP adaptes ;
- des messages d'erreur explicites ;
- des structures JSON previsibles.

### 7.2 Gateway plus robuste

La gateway dispose maintenant :

- d'un wrapper unique pour les appels inter-services ;
- d'un traitement uniforme des erreurs upstream ;
- d'une route directe `POST /api/recommend-treatment` utile pour les tests isoles ;
- d'une orchestration complete des recommandations therapeutiques.

### 7.3 Compatibilite frontend

Les formats de reponse exposes au frontend ont ete preserves autant que possible afin de ne pas casser les vues existantes.

## 8. Tests effectues

### 8.1 Verification statique

Une verification syntaxique complete a ete realisee avec :

- `python -m compileall auth-service data-service api-gateway prediction-service xai-service recommendation-service`

Cette etape confirme que les modules Python modifies sont syntaxiquement valides.

### 8.2 Verification logique locale

Deux validations logiques ont ete executees :

- test de la logique de recommandations therapeutiques rule-based ;
- test du preprocessing des variables biologiques et derivees.

Ces tests ont confirme :

- la generation attendue de recommandations selon les symptomes et le profil ;
- la creation correcte de variables derivees comme `bmi`, `lh_fsh_ratio` et `homa_ir`.

### 8.3 Limite de validation

Le test Docker end-to-end n'a pas pu etre rejoue dans la session de travail la plus recente, car le daemon Docker n'etait pas disponible localement. Le code et la configuration ont ete prepares pour l'execution, mais la validation finale conteneurisee doit etre relancee des que Docker Desktop redevient accessible.

## 9. Conclusion

L'application a ete renforcee sur trois axes principaux :

- la stabilite technique ;
- l'evolutivite de l'architecture ;
- la clarte du code et de la documentation.

L'ajout du `recommendation-service` et la persistance du plan therapeutique dans l'historique enrichissent l'application en allant au-dela de la simple prediction. Le systeme offre desormais une chaine plus complete : collecte clinique, prediction, explicabilite et orientation therapeutique.

Les commentaires ajoutes dans le code facilitent egalement la maintenance, l'onboarding et la soutenance technique du projet. Les prochaines etapes recommandee sont :

- relancer la validation Docker end-to-end ;
- ajouter des tests automatises API et integration ;
- eventuellement remplacer la logique rule-based par un moteur plus evolue une fois la base de connaissances therapeutiques consolidee.

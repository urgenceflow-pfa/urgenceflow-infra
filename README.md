# urgenceflow-infra — Infrastructure commune

Ce dépôt lance, en une commande, tout ce dont les services d'UrgenceFlow ont besoin en local : le bus de messages et les bases de données.

| Service | Utilisé par | Port | Interface web |
|---|---|---|---|
| RabbitMQ | tous les services (messages) | 5672 | http://localhost:15672 |
| SQL Server | Auth | 1433 | — |
| PostgreSQL | Admissions, Scheduling | 5432 | — |
| MySQL | Staff, Notification | 3306 | — |
| MongoDB | Forecast, Simulation | 27017 | — |
| Redis | Dashboard, cache du jumeau | 6379 | — |
| MinIO | ML Pipeline (modèles) | 9000 | http://localhost:9001 |

## Lancer en 3 commandes

Prérequis : Docker Desktop installé et démarré.

```bash
git clone https://github.com/urgenceflow-pfa/urgenceflow-infra.git && cd urgenceflow-infra
cp .env.example .env        # sous Windows PowerShell : copy .env.example .env
docker compose up -d
```

Vérifier : `docker compose ps` (tous les services doivent être *running* ou *healthy*), puis ouvrir http://localhost:15672 et se connecter avec `RABBITMQ_USER` / `RABBITMQ_PASSWORD` du fichier `.env`.

Arrêter : `docker compose down` (ajouter `-v` pour effacer aussi les données).

## Règles

- **Aucun vrai mot de passe dans le dépôt** : il est public. Les valeurs sont dans `.env`, qui est ignoré par Git ; seul `.env.example` (valeurs fictives) est partagé.
- Une base par service : un service ne lit jamais la base d'un autre ; il passe par son API ou par un message RabbitMQ (règle RG28 du DSFD).
- Une branche par tâche (`feature/UF-xx-description`), une Pull Request relue par un autre membre avant la fusion. Voir le Guide Jira de l'équipe sur Confluence.

## Problèmes fréquents

- **Port déjà utilisé** (ex. MySQL installé sur le PC) : arrêter le logiciel local ou changer le port de gauche dans `docker-compose.yml` (ex. `"3307:3306"`).
- **SQL Server ne démarre pas** : le mot de passe doit contenir au moins 8 caractères avec majuscule, minuscule, chiffre et symbole. Il demande aussi environ 2 Go de mémoire pour Docker.

Plus tard : Prometheus + Grafana (monitoring), manifests Kubernetes, déploiement AWS.
Test des règles GitHub (UF-33) — à supprimer

# Outils de test RabbitMQ (`tools/`)

Deux scripts Python permettant de vérifier le fonctionnement du bus de messages **RabbitMQ** d'UrgenceFlow avec un faux événement `patient.arrive` conforme au *Catalogue des messages RabbitMQ* :

- `send_patient_arrive.py` : publie un événement `patient.arrive` sur l'échange `topic` `urgenceflow.events`.
- `listen_events.py` : écoute l'échange `urgenceflow.events` avec la clé `patient.*` et affiche chaque message reçu.

## Prérequis

- **Python 3**
- **Docker Desktop** démarré

## 1. Installer la dépendance Python

```bash
pip install -r tools/requirements.txt
```

*(Sous Windows si `pip` n'est pas dans le PATH : `python -m pip install -r tools/requirements.txt`.)*

## 2. Démarrer RabbitMQ (conteneur isolé)

```bash
docker run -d --name rabbitmq -p 5672:5672 -p 15672:15672 rabbitmq:3.13-management
```

Vérifier que l'interface web répond sur `http://localhost:15672` (identifiant / mot de passe par défaut : `guest` / `guest`).

> **Note (`docker compose`) :** si RabbitMQ est lancé via `docker compose up -d` avec un fichier `.env` à la racine du dépôt, les scripts lisent automatiquement `RABBITMQ_USER` et `RABBITMQ_PASSWORD` depuis `.env` (ou les variables d'environnement).

## 3. Lancer le test (2 terminaux)

**Terminal 1 — Récepteur :**

```bash
python tools/listen_events.py
```

**Terminal 2 — Émetteur :**

```bash
python tools/send_patient_arrive.py
```

Options disponibles :
- `python tools/send_patient_arrive.py --passage-id P-2026-0458 --mode A_PIED`
- `python tools/listen_events.py --binding-key "#"` (pour écouter tous les événements)

## 4. Résultat attendu

Dans le terminal du récepteur :

```text
[ÉCOUTE] exchange=urgenceflow.events binding=patient.* (Ctrl+C pour arrêter)...

[REÇU] routing_key=patient.arrive
{
  "eventId": "3f2a9c1e-7b4d-4e2a-9f10-1a2b3c4d5e6f",
  "occurredAt": "2026-12-09T22:15:00",
  "source": "admissions",
  "passageId": "P-2026-0457",
  "modeArrivee": "AMBULANCE"
}
```

## Arrêter le conteneur RabbitMQ isolé

```bash
docker rm -f rabbitmq
```

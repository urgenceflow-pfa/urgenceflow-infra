#!/usr/bin/env python3
"""Envoie un faux événement `patient.arrive` dans RabbitMQ (UrgenceFlow — UF-35)."""

from __future__ import annotations

import argparse
from datetime import datetime
import json
import os
from pathlib import Path
import sys
import uuid

import pika

EXCHANGE_NAME = "urgenceflow.events"
ROUTING_KEY = "patient.arrive"


def load_dotenv_file(env_path: Path) -> dict[str, str]:
    """Lit un fichier .env simple (cle=valeur) sans dépendance externe."""
    values: dict[str, str] = {}
    if not env_path.is_file():
        return values
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def get_rabbitmq_params() -> pika.ConnectionParameters:
    """Résout la connexion RabbitMQ : variables d'env -> .env racine -> guest/guest."""
    repo_root = Path(__file__).resolve().parent.parent
    dotenv = load_dotenv_file(repo_root / ".env")

    host = os.getenv("RABBITMQ_HOST") or dotenv.get("RABBITMQ_HOST") or "localhost"
    port = int(os.getenv("RABBITMQ_PORT") or dotenv.get("RABBITMQ_PORT") or "5672")
    user = os.getenv("RABBITMQ_USER") or dotenv.get("RABBITMQ_USER") or "guest"
    password = (
        os.getenv("RABBITMQ_PASSWORD") or dotenv.get("RABBITMQ_PASSWORD") or "guest"
    )

    credentials = pika.PlainCredentials(user, password)
    return pika.ConnectionParameters(host=host, port=port, credentials=credentials)


def build_patient_arrive_event(passage_id: str, mode_arrivee: str) -> dict[str, str]:
    """Construit un message `patient.arrive` conforme au catalogue RabbitMQ."""
    return {
        "eventId": str(uuid.uuid4()),
        "occurredAt": datetime.now().strftime("%Y-%m-%dT%H:%M:%S"),
        "source": "admissions",
        "passageId": passage_id,
        "modeArrivee": mode_arrivee,
    }


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Publie un faux événement patient.arrive sur l'échange urgenceflow.events."
    )
    parser.add_argument(
        "--passage-id",
        default="P-2026-0457",
        help="Identifiant du passage patient (défaut : P-2026-0457).",
    )
    parser.add_argument(
        "--mode",
        choices=["A_PIED", "AMBULANCE"],
        default="AMBULANCE",
        help="Mode d'arrivée du patient : A_PIED ou AMBULANCE (défaut : AMBULANCE).",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    event = build_patient_arrive_event(args.passage_id, args.mode)
    payload = json.dumps(event, ensure_ascii=False)

    params = get_rabbitmq_params()
    try:
        connection = pika.BlockingConnection(params)
    except pika.exceptions.AMQPConnectionError as exc:
        print(
            f"[ERREUR] Impossible de se connecter à RabbitMQ ({params.host}:{params.port}) : {exc}",
            file=sys.stderr,
        )
        return 1

    try:
        channel = connection.channel()
        channel.exchange_declare(
            exchange=EXCHANGE_NAME,
            exchange_type="topic",
            durable=True,
        )
        channel.basic_publish(
            exchange=EXCHANGE_NAME,
            routing_key=ROUTING_KEY,
            body=payload.encode("utf-8"),
            properties=pika.BasicProperties(
                content_type="application/json",
                delivery_mode=pika.DeliveryMode.Persistent,
            ),
        )
        print(f"[ENVOYÉ] exchange={EXCHANGE_NAME} routing_key={ROUTING_KEY}")
        print(json.dumps(event, indent=2, ensure_ascii=False))
    finally:
        connection.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

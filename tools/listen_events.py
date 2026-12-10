#!/usr/bin/env python3
"""Écoute les événements `patient.*` sur RabbitMQ (UrgenceFlow — UF-35)."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import sys

import pika

EXCHANGE_NAME = "urgenceflow.events"
DEFAULT_BINDING_KEY = "patient.*"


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


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Écoute les messages RabbitMQ sur l'échange urgenceflow.events."
    )
    parser.add_argument(
        "--binding-key",
        default=DEFAULT_BINDING_KEY,
        help=f"Clé de liaison RabbitMQ (défaut : {DEFAULT_BINDING_KEY}, utiliser '#' pour tout écouter).",
    )
    parser.add_argument(
        "--once",
        action="store_true",
        help="S'arrête proprement après la réception d'un premier message.",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    params = get_rabbitmq_params()

    try:
        connection = pika.BlockingConnection(params)
    except pika.exceptions.AMQPConnectionError as exc:
        print(
            f"[ERREUR] Impossible de se connecter à RabbitMQ ({params.host}:{params.port}) : {exc}",
            file=sys.stderr,
        )
        return 1

    channel = connection.channel()
    channel.exchange_declare(
        exchange=EXCHANGE_NAME,
        exchange_type="topic",
        durable=True,
    )

    result = channel.queue_declare(queue="", exclusive=True)
    queue_name = result.method.queue
    channel.queue_bind(
        exchange=EXCHANGE_NAME,
        queue=queue_name,
        routing_key=args.binding_key,
    )

    def on_message(ch, method, properties, body: bytes) -> None:
        raw_text = body.decode("utf-8", errors="replace")
        print(f"\n[REÇU] routing_key={method.routing_key}")
        try:
            parsed = json.loads(raw_text)
            print(json.dumps(parsed, indent=2, ensure_ascii=False))
        except json.JSONDecodeError:
            print(raw_text)
        sys.stdout.flush()
        if args.once:
            ch.stop_consuming()

    channel.basic_consume(
        queue=queue_name,
        on_message_callback=on_message,
        auto_ack=True,
    )

    print(
        f"[ÉCOUTE] exchange={EXCHANGE_NAME} binding={args.binding_key} "
        f"(Ctrl+C pour arrêter)..."
    )
    sys.stdout.flush()

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\n[ARRÊT] Écoute interrompue par l'utilisateur.")
    finally:
        if connection.is_open:
            connection.close()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())

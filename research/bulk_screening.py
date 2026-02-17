import pika
import json
import csv
import os
import time


def connect_rabbitmq(max_retries=5, delay=3):
    """Establish RabbitMQ connection with retry logic."""
    host = os.getenv('RABBITMQ_HOST', 'localhost')
    user = os.getenv('RABBITMQ_USER', 'sims_admin')
    passwd = os.getenv('RABBITMQ_PASS', 'sims_password')
    credentials = pika.PlainCredentials(user, passwd)

    for attempt in range(1, max_retries + 1):
        try:
            connection = pika.BlockingConnection(
                pika.ConnectionParameters(host=host, credentials=credentials)
            )
            print(f"[✓] Conectado ao RabbitMQ ({host}) na tentativa {attempt}")
            return connection
        except pika.exceptions.AMQPConnectionError as e:
            print(f"[!] Tentativa {attempt}/{max_retries} falhou: {e}")
            if attempt < max_retries:
                time.sleep(delay)

    raise ConnectionError(f"Falha ao conectar ao RabbitMQ após {max_retries} tentativas.")


def load_compounds(csv_path):
    """Load compound names from a CSV file (column 'name')."""
    compounds = []
    with open(csv_path, mode='r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            name = row.get('name', '').strip()
            if name:
                compounds.append(name)
    return compounds


def send_to_sims(compound_list):
    """Send a list of compound names to the SIMS identification queue."""
    connection = connect_rabbitmq()
    channel = connection.channel()

    channel.queue_declare(queue='id.request.q', durable=True)

    print(f"[*] Enviando {len(compound_list)} compostos para processamento...")

    for name in compound_list:
        message = {"name": name}
        channel.basic_publish(
            exchange='',
            routing_key='id.request.q',
            body=json.dumps(message),
            properties=pika.BasicProperties(delivery_mode=2)
        )
        print(f" [x] Enviado: {name}")

    connection.close()
    print(f"[✓] Todos os {len(compound_list)} compostos enviados com sucesso.")


if __name__ == "__main__":
    # Reads compounds from input/compounds.csv
    input_csv = os.path.join('input', 'compounds.csv')

    if os.path.exists(input_csv):
        plastificantes = load_compounds(input_csv)
        print(f"[*] Carregados {len(plastificantes)} compostos de {input_csv}")
    else:
        # Fallback: lista padrão para o estudo de caso ACS
        print(f"[!] {input_csv} não encontrado. Usando lista padrão.")
        plastificantes = [
            "Di(2-ethylhexyl) phthalate",
            "Acetyl tributyl citrate",
            "Di(2-ethylhexyl) adipate",
            "Dibutyl phthalate"
        ]

    send_to_sims(plastificantes)
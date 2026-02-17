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


def export_results():
    """Listen to RabbitMQ results queue and export to CSV in output/."""
    connection = connect_rabbitmq()
    channel = connection.channel()

    channel.queue_declare(queue='results.q', durable=True)

    file_path = os.path.join('output', 'screening_results.csv')
    os.makedirs(os.path.dirname(file_path), exist_ok=True)

    header = [
        'Nome', 'SMILES',
        # Core descriptors
        'LogP', 'MW (Da)', 'TPSA',
        # Extended descriptors (Lipinski)
        'HBD', 'HBA', 'Rotatable Bonds', 'Lipinski Violations',
        # Risk classification
        'Risco Toxicológico', 'ML Confidence', 'ML Method', 'Domínio AD',
        # GHS data
        'GHS Signal', 'GHS Hazard', 'GHS Precautionary',
        # Surrogate LCA
        'Aquatic Toxicity', 'Biodegradability', 'Sustainability Score'
    ]

    if not os.path.exists(file_path):
        with open(file_path, mode='w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(header)

    print(f"[*] Aguardando resultados para exportação em {file_path}...")
    print(f"[*] Colunas: {len(header)} ({', '.join(header[:5])}...)")
    print("[*] Pressione Ctrl+C para encerrar e salvar tudo.")

    def callback(ch, method, properties, body):
        try:
            data = json.loads(body)

            with open(file_path, mode='a', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                writer.writerow([
                    data.get('name'),
                    data.get('smiles'),
                    # Core
                    data.get('logp', 0),
                    data.get('mw', 0),
                    data.get('tpsa', 0),
                    # Extended
                    data.get('hbd', 'N/A'),
                    data.get('hba', 'N/A'),
                    data.get('rotatable_bonds', 'N/A'),
                    data.get('lipinski_violations', 'N/A'),
                    # Risk + ML
                    data.get('toxic_risk', 'N/A'),
                    data.get('ml_confidence', 'N/A'),
                    data.get('ml_method', 'N/A'),
                    data.get('applicability_domain', 'N/A'),
                    # GHS
                    data.get('ghs_signal', 'N/A'),
                    data.get('ghs_hazard_statements', ''),
                    data.get('ghs_precautionary_statements', ''),
                    # LCA
                    data.get('aquatic_toxicity', 'N/A'),
                    data.get('biodegradability', 'N/A'),
                    data.get('sustainability_score', 'N/A'),
                ])
                f.flush()
                os.fsync(f.fileno())

            print(f" [✓] Registrado: {data.get('name')} | Risk: {data.get('toxic_risk')} | Sustainability: {data.get('sustainability_score')}")
            ch.basic_ack(delivery_tag=method.delivery_tag)

        except Exception as e:
            print(f" [!] Erro ao processar mensagem: {e}")

    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='results.q', on_message_callback=callback)

    try:
        channel.start_consuming()
    except KeyboardInterrupt:
        print("\n [!] Encerrando gravador e finalizando arquivo...")
        channel.stop_consuming()
    finally:
        connection.close()


if __name__ == "__main__":
    export_results()
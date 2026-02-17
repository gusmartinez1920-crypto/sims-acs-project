import pika
import json
# Aqui está a mudança de caminho (import relativo ao PYTHONPATH /app)
from adapters.pubchem_client import PubChemClient

client = PubChemClient()

def start_identification_service():
    # Conecta ao RabbitMQ usando o nome do serviço definido no Docker
    credentials = pika.PlainCredentials('sims_admin', 'sims_password')
    connection = pika.BlockingConnection(pika.ConnectionParameters(host='rabbitmq', credentials=credentials))
    channel = connection.channel()

    # Fila de entrada para solicitações de identificação
    channel.queue_declare(queue='id.request.q', durable=True)
    # Fila de saída para o Toxicology Service
    channel.queue_declare(queue='tox.predict.q', durable=True)

    def callback(ch, method, properties, body):
        request_data = json.loads(body)
        compound_name = request_data.get('name')
        
        print(f" [CSM] Buscando dados para: {compound_name}")
        
        # Busca no PubChem via Adaptador [cite: 19, 62]
        chem_data = client.get_data_by_name(compound_name)
        
        if chem_data:
            # Envia os dados padronizados (SMILES) para a próxima fila [cite: 71, 115]
            channel.basic_publish(
                exchange='',
                routing_key='tox.predict.q',
                body=json.dumps(chem_data),
                properties=pika.BasicProperties(delivery_mode=2)
            )
            print(f" [V] Dados de {compound_name} enviados para Toxicologia.")
        
        ch.basic_ack(delivery_tag=method.delivery_tag)

    channel.basic_consume(queue='id.request.q', on_message_callback=callback)
    print(" [*] Identification Service (CSM) aguardando nomes de compostos...")
    channel.start_consuming()

if __name__ == "__main__":
    start_identification_service()
import pika
import json
from core.qsar_modeling import predict_toxicity

def start_worker():
    # 1. Configuração de Credenciais e Conexão
    credentials = pika.PlainCredentials('sims_admin', 'sims_password')
    connection = pika.BlockingConnection(
        pika.ConnectionParameters(host='rabbitmq', credentials=credentials)
    )
    
    channel = connection.channel()

    # 2. Declaração das Filas
    # Fila de Entrada: Onde chegam os SMILES
    channel.queue_declare(queue='tox.predict.q', durable=True)
    
    # Fila de Saída: Para onde enviamos os resultados consolidados (CSV)
    channel.queue_declare(queue='results.q', durable=True)

    def callback(ch, method, properties, body):
        try:
            input_data = json.loads(body)
            print(f"[*] Analisando quimicamente: {input_data.get('name')}")
            
            # 3. Execução do Motor de Ciência (RDKit + QSAR)
            results = predict_toxicity(input_data.get('smiles'))
            
            # 4. Consolidação do Relatório Final
            final_report = {**input_data, **results}
            print(f"[V] Score Gerado: {final_report['toxic_risk']} | LogP: {final_report.get('logp')}")
            
            # 5. Publicação para a Fila de Resultados (Para o CSV)
            channel.basic_publish(
                exchange='',
                routing_key='results.q',
                body=json.dumps(final_report),
                properties=pika.BasicProperties(
                    delivery_mode=2, # Torna a mensagem persistente
                )
            )
            
            # Confirma o processamento para o RabbitMQ
            ch.basic_ack(delivery_tag=method.delivery_tag)
            
        except Exception as e:
            print(f"[!] Erro ao processar molécula: {e}")
            # Em caso de erro, rejeitamos a mensagem para não travar a fila
            ch.basic_nack(delivery_tag=method.delivery_tag, requeue=False)

    # 6. Configuração de Consumo
    # qos(1) garante que o serviço processe uma molécula por vez, mantendo a estabilidade
    channel.basic_qos(prefetch_count=1)
    channel.basic_consume(queue='tox.predict.q', on_message_callback=callback)

    print(" [*] Toxicology Service (QSAR Engine) operacional e aguardando moléculas...")
    channel.start_consuming()

if __name__ == "__main__":
    start_worker()
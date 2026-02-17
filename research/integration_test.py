import pika
import json

def test_connection():
    try:
        connection = pika.BlockingConnection(pika.ConnectionParameters(host='localhost', credentials=pika.PlainCredentials('sims_admin', 'sims_password')))
        print("✅ Conexão com RabbitMQ: OK")
        connection.close()
    except Exception as e:
        print(f"❌ Erro: {e}")

if __name__ == "__main__":
    test_connection()

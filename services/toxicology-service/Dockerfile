FROM python:3.9-slim

# Dependências de sistema para RDKit
RUN apt-get update && apt-get install -y libxrender1 libxext6 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Instalação das bibliotecas científicas
RUN pip install "numpy<2" pubchempy rdkit-pypi pika pandas scikit-learn

# Copia o conteúdo da pasta app para dentro de /app no container
COPY ./app /app

# Train QSAR model at build time (serializes to qsar_model.pkl)
RUN python -c "import sys; sys.path.insert(0, '/app'); from core.train_model import train; train()"

# Define o caminho de busca do Python para a raiz /app
ENV PYTHONPATH=/app

CMD ["python", "main.py"]
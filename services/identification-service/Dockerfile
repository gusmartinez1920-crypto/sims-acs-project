FROM python:3.9-slim
RUN apt-get update && apt-get install -y libxrender1 libxext6 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
RUN pip install "numpy<2" pubchempy rdkit-pypi pika pandas scikit-learn
COPY ./app /app
ENV PYTHONPATH=/app
CMD ["python", "main.py"]

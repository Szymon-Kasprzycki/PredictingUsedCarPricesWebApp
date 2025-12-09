FROM python:3.12-slim

WORKDIR /app

COPY ./model ./model
COPY *.py ./

RUN mkdir -p /app/data
COPY ./data/options.json /app/data

COPY ./requirements.txt . 
RUN pip install --no-cache-dir -r requirements.txt

EXPOSE 8000

CMD ["python", "main.py"]
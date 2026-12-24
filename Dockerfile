FROM python:3.12-alpine
COPY server.py /app/server.py
COPY workout_guide.py /app/workout_guide.py
COPY version.json /app/version.json
COPY static /static
WORKDIR /app
ENV STATIC_DIR=/static DATA_DIR=/data PORT=8420 TLS_CERT=/tls/cert.pem TLS_KEY=/tls/key.pem
EXPOSE 8420
CMD ["python3", "server.py"]

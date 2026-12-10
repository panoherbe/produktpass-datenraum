# Construct-X-Kernontologien in festem Stand: beim Bauen geholt, zur Laufzeit keine Verbindung nach außen nötig.
FROM alpine/git:2.47.2 AS ontologien
ARG ONTOLOGIES_COMMIT=8bc84b6
RUN git clone -q https://github.com/project-construct-x/constructx-ontologies.git /constructx-ontologies \
 && git -C /constructx-ontologies -c advice.detachedHead=false checkout -q "$ONTOLOGIES_COMMIT" \
 && rm -rf /constructx-ontologies/.git

FROM python:3.13-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1 ONTOLOGIEN=/opt/constructx-ontologies
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=ontologien /constructx-ontologies /opt/constructx-ontologies
COPY wandler ./wandler
COPY dienst ./dienst
COPY datenraum ./datenraum
COPY formen ./formen
COPY vorlagen ./vorlagen
COPY daten/bmecat ./daten/bmecat
RUN useradd --system --uid 10001 dienst
USER 10001
EXPOSE 8000
HEALTHCHECK --interval=5s --timeout=3s --retries=20 CMD python -c "import urllib.request,json,sys; d=json.load(urllib.request.urlopen('http://127.0.0.1:8000/gesund')); sys.exit(0 if d['paesse'] else 1)"
CMD ["uvicorn", "dienst.app:app", "--host", "0.0.0.0", "--port", "8000"]

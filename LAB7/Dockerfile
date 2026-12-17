FROM enbaka/audiostream:2.0

RUN pip install --no-cache-dir pytest==8.3.4 httpx==0.28.1

COPY app ./app
COPY templates ./templates
COPY tests ./tests

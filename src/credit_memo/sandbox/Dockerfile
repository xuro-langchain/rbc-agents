# credit-analytics: the image every analyst sandbox boots from. Bump VERSION when it changes.
FROM python:3.12-slim
RUN pip install --no-cache-dir "pandas==2.2.*" "openpyxl==3.1.*"
COPY creditlib.py /usr/local/lib/python3.12/site-packages/creditlib.py
WORKDIR /work

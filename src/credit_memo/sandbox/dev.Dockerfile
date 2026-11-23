# creditlib-dev: where the library's maintainers work. The library and its tests are in /work/creditlib.
# Each trial of the Harbor maintenance suite boots from this image.
FROM python:3.12-slim
RUN pip install --no-cache-dir "pandas==2.2.*" "openpyxl==3.1.*" "pytest==8.*"
COPY creditlib.py trend.py /work/creditlib/
COPY tests /work/creditlib/tests
WORKDIR /work/creditlib

# creditlib-suite: the repository that the maintenance suite's tasks start from.
# It is a snapshot of the library, kept apart from the live one in src/credit_memo/sandbox.
# A task is an issue against this snapshot. When an issue is fixed in the live library, its
# task must still start from the library that has the fault. Change the snapshot only
# together with the tasks, and add one to VERSION when you do.
FROM python:3.12-slim
RUN pip install --no-cache-dir "pandas==2.2.*" "openpyxl==3.1.*" "pytest==8.*"
COPY creditlib.py trend.py /work/creditlib/
COPY tests /work/creditlib/tests
WORKDIR /work/creditlib

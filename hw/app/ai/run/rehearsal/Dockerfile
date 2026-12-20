# container ซ้อม session.sh (FAKE_MODEL=1) · ไม่มี GPU · torch/ultralytics (CPU) mount จาก venv ที่มีอยู่ที่ /venv-sp
FROM python:3.12-slim
RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends nginx ffmpeg git curl procps util-linux \
        libgl1 libglib2.0-0 ca-certificates >/dev/null && rm -rf /var/lib/apt/lists/*
RUN pip install -q --root-user-action=ignore "fastapi==0.168.3" "uvicorn[standard]==0.58.0" pillow
ENV PYTHONPATH=/venv-sp TZ=UTC

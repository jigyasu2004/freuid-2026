# FREUID 2026 frozen private-track inference image.
# Build-time downloads are hash-verified; runtime requires no network.
FROM nvidia/cuda:13.0.1-cudnn-runtime-ubuntu24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PYTHONPATH=/app/third_party/etri_mobilityai/src \
    OMP_NUM_THREADS=4

RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 python3-pip libglib2.0-0 curl ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app
RUN pip3 install --no-cache-dir --break-system-packages \
        torch==2.12.0 --index-url https://download.pytorch.org/whl/cu130 && \
    pip3 install --no-cache-dir --break-system-packages \
        timm==1.0.27 albumentations==2.0.8 opencv-python-headless==4.13.0.92 \
        numpy==2.4.6 pandas==3.0.3 scipy==1.17.1 scikit-learn==1.9.0 \
        pillow==12.2.0 pyyaml==6.0.3 pyarrow==24.0.0

COPY third_party/etri_mobilityai/src/ /app/third_party/etri_mobilityai/src/
COPY third_party/etri_mobilityai/scripts/docker_infer.py \
     /app/third_party/etri_mobilityai/scripts/docker_infer.py
COPY scripts/docker_infer.py /app/scripts/docker_infer.py

ARG WEIGHTS_BASE=https://github.com/hoppery/freuid-challenge-2026/releases/download/weights-v1
RUN set -eu; \
    mkdir -p /app/checkpoints/exp_e6_fda /app/checkpoints/exp_e6reg_fda1120; \
    curl -fSL "$WEIGHTS_BASE/e6_fda_ep2.pt" \
        -o /app/checkpoints/exp_e6_fda/epoch2.pt; \
    curl -fSL "$WEIGHTS_BASE/e6reg_fda1120_ep1.pt" \
        -o /app/checkpoints/exp_e6reg_fda1120/epoch1.pt; \
    { \
      echo "990703a5bee241747b527fb4b3aa202f94e5871c100ca6cd1d2cd51308580e48  /app/checkpoints/exp_e6_fda/epoch2.pt"; \
      echo "e30b6bcfa7636cefa7ae633884ceed290cbee11bcedbff57a77413ffc35699d0  /app/checkpoints/exp_e6reg_fda1120/epoch1.pt"; \
    } >/tmp/weights.sha256; \
    sha256sum -c /tmp/weights.sha256; \
    rm /tmp/weights.sha256

ENV HOME=/home/ubuntu
USER 1000

ENTRYPOINT ["python3", "/app/scripts/docker_infer.py"]

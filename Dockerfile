FROM python:3.11-slim

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

RUN apt-get update -qq && apt-get install -y -qq --no-install-recommends \
    git \
    aria2 \
    ffmpeg \
    p7zip-full \
    mkvtoolnix \
    libmediainfo0v5 \
    gcc \
    libc6-dev \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /content

RUN git clone --depth 1 https://github.com/XronTrix10/Telegram-Leecher /content/Telegram-Leecher

RUN pip install --no-cache-dir pymediainfo pyaes pymongo motor dnspython setuptools wheel && \
    pip install --no-cache-dir pyrofork==2.2.11 --no-deps && \
    pip install --no-cache-dir -r /content/Telegram-Leecher/requirements.txt --no-deps && \
    pip install --no-cache-dir GPUtil aiohttp moviepy natsort Pillow psutil pytz requests tgcrypto uvloop yt_dlp

WORKDIR /app
COPY colab_worker.py bot_settings.json render_entrypoint.py /app/

RUN python3 -c "import os, json, shutil, colab_worker; \
    os.makedirs('/content/Telegram-Leecher', exist_ok=True); \
    colab_worker.apply_all_patches()"

EXPOSE 10000

CMD ["python3", "/app/render_entrypoint.py"]

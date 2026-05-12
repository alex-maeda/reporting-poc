FROM python:3.11-slim AS base

WORKDIR /app

# Install system dependencies, including ffmpeg
#RUN apt-get update && apt-get install -y \
#    build-essential \
#    default-libmysqlclient-dev \
#    libffi-dev \
#    openssh-client \
#    ffmpeg \
#    && rm -rf /var/lib/apt/lists/*

RUN apt-get update && apt-get install -y \
   #     libportaudio2 libportaudiocpp0 portaudio19-dev \
        python3-dev \
        build-essential \
        && rm -rf /var/lib/apt/lists/*

# Copy requirement files first for caching
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel
RUN pip install numpy==1.26.4 pyarrow==16.1.0 --only-binary=:all:

RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Expose ports (FastAPI 8000, Streamlit 8501)
EXPOSE 8000
RUN pwd && ls /app

CMD ["python", "/app/main.py"]

FROM python:3.12-slim-trixie
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 SPINFX_CONTAINER=1 SPINFX_DATA=/data/spinfx
WORKDIR /opt/spinfx
RUN apt-get update && apt-get install -y --no-install-recommends pipewire pipewire-bin wireplumber libspa-0.2-bluetooth pulseaudio-utils libgomp1 ca-certificates iputils-ping \
    && rm -rf /var/lib/apt/lists/* && useradd -r -m spinfx
COPY requirements*.txt ./
RUN pip install --no-cache-dir --only-binary=:all: -r requirements.txt
COPY *.py ./
COPY studio ./studio
COPY toothspin ./toothspin
COPY toothspin/conf/*.conf /etc/wireplumber/wireplumber.conf.d/
COPY toothspin/conf/pipewire.conf.d/*.conf /etc/pipewire/pipewire.conf.d/
ENV XDG_RUNTIME_DIR=/tmp/spinfx-toothspin XDG_STATE_HOME=/tmp/spinfx-toothspin/state
COPY LICENSE.txt NOTICE.md ./
RUN python -c 'import app, bt_feed, bt_pair, bt_pulse, av, aiosendspin, zeroconf; assert len(app.EFFECTS)==100'
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 CMD ["python","-c","import urllib.request;urllib.request.urlopen('http://127.0.0.1:8876/api/info',timeout=3).close()"]
ENTRYPOINT ["python","/opt/spinfx/app.py"]

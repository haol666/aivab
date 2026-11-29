# rebucca 合规分支镜像
# 基础镜像 python:3.10-slim（Debian），仅安装宽松许可依赖
FROM python:3.10-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    TZ=Asia/Shanghai

WORKDIR /opt/rebucca

# fonts-noto-cjk 为 SIL OFL 1.1 中文字体：报警快照中文标签依赖它，
# 本仓库不再内置任何字体文件（原 static/fonts/tsimhei.ttf 为商业字体，已移除）。
# ffmpeg 为 Debian 发行版构建（含 GPL 组件）：随镜像分发时，其对应源码可从
# Debian 源站获取；若交付要求严格 LGPL，请自行编译 --disable-gpl 版本后替换。
RUN apt-get update && apt-get install -y --no-install-recommends \
        fonts-noto-cjk \
        ffmpeg \
        libgl1 \
        libglib2.0-0 \
        libsrtp2-1 \
        tzdata \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY requirements-linux.txt ./
RUN pip install -r requirements-linux.txt

COPY . .

EXPOSE 10001 10002 10554 10935

# 注意：需要使用带 autoreload 的 runserver，让子进程（RUN_MAIN=true）负责启动
# MediaServer / 推理等服务；加 --noreload 会导致 app.apps.ready() 跳过服务初始化。
CMD ["python", "manage.py", "runserver", "0.0.0.0:10001"]

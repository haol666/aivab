# 许可合规改造说明（Compliance Branch）

本分支基于上游 `rebucca`（MIT）做**许可合规化改造**，目标：交付物中不含任何 AGPL / GPL 传染性组件，不含未授权商业字体，可直接用于闭源交付与政企私有化部署。

上游仓库：`https://github.com/yuturuishi/rebucca`　｜　本改造：`haol666/rebucca` 分支 `compliance/mit-clean`

---

## 1. 改造前后对照

| 项目 | 改造前 | 改造后 |
|---|---|---|
| 检测引擎 | `yolo_pytorch`（Ultralytics，**AGPL-3.0**）为主引擎 | 移除。仅保留 `onnxruntime`(MIT) / `openvino`(Apache-2.0) + `D-FINE`(Apache-2.0) |
| 预置权重 | `static/upload/weight/20260705130932_yolo11n.{pt,onnx,xml,bin}` | **删除**（AGPL 派生权重，且 `.onnx/.xml` 由 AGPL 模型导出，同受约束） |
| 依赖 | `ultralytics>=8.0.0`、`torch>=2.0.0` | **移除**（依赖体积由 2~3 GB 降至约 300 MB） |
| 中文字体 | `static/fonts/tsimhei.ttf`（9.3 MB，疑似 SimHei 商业字体） | **删除**。改为部署侧自备：`config.json` 的 `fontPath` → `static/fonts/` 自放 → 系统 Noto CJK / 文泉驿 |
| 引擎列表 | 三引擎（含 AGPL） | 两引擎；`list_engines()` 不再返回 `yolo_pytorch` |
| 上传白名单 | 允许 `.pt` / `.engine` | 移除 `.pt` / `.engine`（其余 `.onnx/.xml/.bin/.model/.yaml/.labels/.names` 不变） |
| 历史配置兼容 | — | `yolo_pytorch` / `yolopytorch` / `pytorch` 自动**降级**到 `onnxruntime` 并告警，不抛异常 |
| CI | 无 | 新增 `.github/workflows/build.yml`：许可门禁 → 字节编译 → Django 自检 → 引擎注册表断言 → 源码产物；可选 Docker 镜像构建与冒烟 |

## 2. 为什么必须删 `.pt` 以外的 `.onnx` / `.xml`

Ultralytics 的许可口径是：**用其代码训练或导出的模型，同受 AGPL-3.0 约束**。因此 `yolo11n.onnx`、`yolo11n.xml/.bin` 虽然格式上是 ONNX / IR，但来源是 AGPL 模型，不能算“干净”。要保住 YOLO 系权重，必须用**非 AGPL 框架**（如 D-FINE 官方训练代码、YOLOX、RT-DETR、PicoDet）重新训练或导出。

> 换句话说：**换引擎不解决问题，换权重来源才解决问题。**

## 3. 存量数据影响

- 已建的小模型记录若 `inference_engine = yolo_pytorch`：运行时会自动降级到 `onnxruntime`；若其 `model_file` 是 `.pt`，加载会失败并报错——需在本地重新导出为 ONNX/OV 后重新上传。
- 已建记录的 `algorithm_type = yolo5/yolo8/yolo11/yolo26` **不受影响**：`OnnxEngine` + `yolo_postprocess` 仍支持这些 ONNX 布局（yolo5/yolo8/yolo11/yolo26 的 detect/segment/classify/pose/obb）。
- D-FINE 默认模型（`static/upload/weight/dfine/*`，Apache-2.0）继续由 `seed_defaults` 自动注册，无需干预。

## 4. 字体策略（重点）

本仓库**不再分发任何字体文件**。运行期字体按优先级查找（`app/utils/DrawUtils.py::_font_candidates`）：

1. `config.json` → `fontPath`（相对项目根或绝对路径）；推荐 SIL OFL 字体，如**思源黑体 Source Han Sans** / **Noto Sans CJK SC**
2. `static/fonts/*.ttf|*.otf|*.ttc`（部署方自行放入其已获授权的字体）
3. 操作系统字体：Windows 微软雅黑/黑体（部署方自身已授权时）、Linux Noto CJK（Debian/Arch/Alpine 路径均覆盖）、文泉驿、DejaVu（仅 ASCII 兜底）

`.ttc` 合集默认取 `index=2`（简体中文字面），失败再退回 `index=0`，避免中文缺字。

部署建议：

```bash
# Debian/Ubuntu
apt-get install -y fonts-noto-cjk
# 然后保持 config.json 的 fontPath 为空，让其自动发现
```

## 4.1 ZLMediaKit 重编（OpenSSL 3 静态链接）

上游 ZLMediaKit **没有任何 release / tag / 预编译产物**（已核实：GitHub releases 与 tags 均为空），原 `zlm/bin.*` 是厂商 2025/05/11 自编的 master 构建，链接已 EOL 的 OpenSSL 1.1.1。本分支改为自建：

| 项 | 取值 |
|---|---|
| 源码 | `ZLMediaKit/ZLMediaKit` @ `5db25916ab258ff9069fc5eea8427458d5288f23`（2026-11-25） |
| OpenSSL | `openssl-3.5.9` 源码编译，`no-shared`（静态 `libssl.a`/`libcrypto.a`） |
| 构建选项 | `ENABLE_WEBRTC=ON`、`ENABLE_OPENSSL=ON`、`ENABLE_PLAYER=ON`、`ENABLE_RTPPROXY=ON`、`ENABLE_MP4=ON`、`ENABLE_HLS=ON`；**`ENABLE_SRT=OFF`、`ENABLE_FFMPEG=OFF`、`ENABLE_TESTS=OFF`** |
| RPATH | `$ORIGIN`（bin 目录内自寻依赖，不再需要把目录塞进 `LD_LIBRARY_PATH`） |
| 产物 | `zlm/bin.x86.gcc9.4/rebucca_zlm`（14.8 MB，`100755`）、`libsrtp2.so.1`（Ubuntu 22.04 2.4.2，随包附带）、`version.txt` |
| 校验 | `readelf -d` 只剩 `libc.so.6` / `ld-linux-x86-64.so.2`；`strings` 含 `OpenSSL 3.5.9 29 Sep 2026`；冒烟日志出现 `ZLMediaKit(git hash:5db2591...)`、RTSP `:10554` 与 RTMP `:10935` 监听 |

**ARM64 版（与 x86 同配方）**：`runs-on: ubuntu-22.04-arm` 原生构建，OpenSSL 的 target 由 `uname -m` 自动选择 `linux-aarch64`；产物 `zlm/bin.arm.gcc9.4/rebucca_zlm`（13.62 MB，`100755`，sha256 `13240a67…`），冒烟日志同样出现 RTSP `:10554`、RTMP `:10935`、HTTP `:10002`、RTP `:30001` 监听。差异：ARM 版的 `libstdc++.so.6` / `libgcc_s.so.1` 是**动态**依赖（x86 版为静态），目标系统需具备标准 C++ 运行库——麒麟/统信/Ubuntu 默认都有。

**与厂商版的差异（均为已知、可控）**

1. `ENABLE_SRT=OFF`：原 `config.ini` 中 `srt.port=0`（本就没启用），运行日志会出现 5 条 `unknow config: srt.*` 警告，无害。若将来要开 SRT，需重编并加 `-DENABLE_SRT=ON`（依赖 libsrt）。
2. `ENABLE_FFMPEG=OFF`：厂商版同样未随包附带 libavcodec，rebucca 的录像走自身 ffmpeg 子进程（`app/recording/manager.py`），不依赖 ZLM 的转码能力。
3. **运行环境要求提升到 glibc ≥ 2.35 / libstdc++（GCC 11）**：构建机为 ubuntu-22.04，旧版是 gcc9.4 环境。Ubuntu 22.04+/Debian 12+/麒麟 V10 SP3 以上满足；CentOS 7 / Ubuntu 20.04 不满足，需在更老环境重编。
4. 缺失 `default.pem` 时会有 3 条 `BIO_new_file failed` 警告——原厂商版同样如此，且 `sslport=0`，不影响功能。

**如何复现 / 重编**：`.github/workflows/build.yml` 中 `workflow_dispatch` 勾选 `zlm` → 重编 x86_64 并回写 `zlm/rebuild-x86`；勾选 `zlm_arm` → 重编 ARM64 并回写 `zlm/rebuild-arm`。两个 job 共用同一配方（仅 target 与 runner 不同）。Windows 版仍需 MSVC 环境，尚未重编。

## 5. 仍需注意（本分支未改动，交付前请自行确认）

| 项 | 说明 |
|---|---|
| ~~`zlm/bin.*` 内含 OpenSSL 1.1.1~~ **已处理** | `zlm/bin.x86.gcc9.4` 已用 ZLMediaKit 源码（commit `5db25916`）重编：OpenSSL **3.5.9 静态链接**，`readelf -d` 仅剩 `libc`/`ld-linux`，`libssl.so.1.1`/`libcrypto.so.1.1` 已删除。**ARM / Windows 变体仍为厂商原版**，需按同一配方自编（见 §4.1） |
| **FFmpeg** | 代码按 PATH 调用。**不要**把带 `--enable-gpl` 的构建随镜像/安装包分发；Dockerfile 中用 Debian 发行版 ffmpeg，需随镜像提供其源码获取途径（Debian 源站） |
| `pyinstaller` GPL-2.0 + bootloader 例外 | 保留可用；不能接受则改 Nuitka(Apache-2.0) 或 venv/容器部署 |
| `config.json` 内 `safe` / `mediaSecret` 为固定值 | 属安全项非许可项，生产部署请改为随机值 |
| 版本检查外联 `http://www.yuturuishi.com/api/rebucca/checkVersion` | 明文 HTTP 且上报主机名/IP；内网交付应拦截或留空该地址 |
| 默认账号 `admin/admin888` | 首次部署务必改密 |
| `config.json` 出厂 `mediaStartPath` 是 **Windows 路径**（上游缺陷） | 在 Linux / 容器里媒体服务永远不启动（`MediaServerManager.start()` 直接返回「文件不存在」）。已在本分支修复：`_paths()` 增加按平台回落（win32 → `bin.x86.windows10`；POSIX → `bin.x86.gcc9.4`，其次 `bin.arm.gcc9.4`），并新增 `_exe_usable()` 排除非本平台产物（Linux 上 `.exe` 文件存在但不可执行，会让回落判断失效）。另按 `platform.machine()` 决定目录优先顺序（aarch64 先 `bin.arm.gcc9.4`），并校验 ELF 机器类型（`e_machine` 62=x86_64 / 183=aarch64），避免 ARM 盒子误跑 x86 二进制 |
| 上游 `requirements` 锁定 `onnxruntime==1.30.0` **在 PyPI 不存在** | 实测 `pip install` 直接报 `No matching distribution found`（1.24+ 起不再提供 cp310 wheel）。本分支已改为 `onnxruntime==1.23.2`（Python 3.10 下最新稳定版）。若升级到 Python 3.12，可再提高到 1.32.x |

## 6. 本地自检

```bash
# 1) 确认无 AGPL 组件
grep -rnE '^\s*(import|from)\s+(ultralytics|torch)\b' --include='*.py' .
grep -nE '^\s*(ultralytics|torch)' requirements-*.txt
find . -name '*.pt' -not -path './.git/*'

# 2) 引擎注册表
python -c "import os,django;os.environ['DJANGO_SETTINGS_MODULE']='framework.settings';django.setup()"
python - <<'PY'
import os, django
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "framework.settings")
django.setup()
from app.analysis.engines.factory import list_engines
print([e["name"] for e in list_engines()])
PY

# 3) 字体
python -c "from app.utils.DrawUtils import _font_candidates;print(_font_candidates())"

# 4) 许可清单（SBOM）
pip install pip-licenses && pip-licenses --format=csv --with-license-file > third_party_licenses.csv
```

## 7. 许可与归属

- 上游代码版权归 `rebucca` 原作者，遵循 MIT；本分支的修改同样以 MIT 发布，保留原始版权声明。
- 本分支删除的文件不改变上游仓库及原作者的权利主张。
- 第三方组件义务见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

# 第三方组件与许可声明（THIRD-PARTY NOTICES）

本分支交付物包含的第三方组件及其许可义务如下。**不含任何 AGPL / GPL 传染性组件**（`pyinstaller` 仅作为可选打包工具，见下文）。

## 一、运行时 Python 依赖

| 组件 | 版本 | 许可 | 义务 |
|---|---|---|---|
| Django | 5.0.4 | BSD-3-Clause | 保留版权与许可声明 |
| psutil | 5.9.1 | BSD-3-Clause | 同上 |
| requests | 2.28.2 | Apache-2.0 | 保留 NOTICE（如有） |
| xlrd | 1.2.0 | BSD-3-Clause | 保留版权声明 |
| openpyxl | 3.1.2 | MIT | 保留版权声明 |
| onvif_zeep | 0.2.12 | MIT | 同上 |
| Pillow | 10.4.0 | MIT-CMU (HPND) | 同上 |
| cryptography | 46.0.4 | Apache-2.0 / BSD-3-Clause | 同上 |
| opencv-python | 4.10.0.84 | Apache-2.0（不含 nonfree 模块） | 同上 |
| numpy | 1.26.4 | BSD-3-Clause | 同上 |
| onnxruntime | 1.30.0 | MIT | 同上 |
| openai | >=2.0.0 | Apache-2.0 | 同上 |
| openvino | 2024.6.0 | Apache-2.0 | 同上 |
| pyinstaller（仅打包时） | 6.11.1 | GPL-2.0-or-later **+ bootloader 例外** | 例外条款允许打包产物按任意许可分发；不得修改 bootloader 后仍主张该例外；建议在交付声明中列出 |

## 二、推理与模型

| 组件 | 许可 | 说明 |
|---|---|---|
| D-FINE 算法框架 | Apache-2.0 | 内置 `static/upload/weight/dfine/` 权重为 D-FINE 官方 COCO 权重，可商用；对外交付建议换自训权重以规避数据集来源争议 |
| ONNX Runtime / OpenVINO 运行时 | MIT / Apache-2.0 | 见上表 |
| ~~Ultralytics YOLO / torch~~ | ~~AGPL-3.0~~ | **已移除**：引擎、依赖、`.pt/.onnx/.xml/.bin` 权重全部删除 |

## 三、流媒体

| 组件 | 许可 | 说明 |
|---|---|---|
| ZLMediaKit（`zlm/bin.x86.gcc9.4` 已由本仓库自源码重编，commit `5db25916`） | MIT | 上游 `zlm/THIRD_PARTY_LICENSES` 声明：ZLM(MIT) / OpenSSL / libsrtp(BSD-3-Clause) |
| OpenSSL 3.5.9（**静态链接**进 `rebucca_zlm`） | Apache-2.0 | 已由 1.1.1（EOL）升级；运行期无 `libssl`/`libcrypto` 动态依赖，保留 OpenSSL 许可声明即可 |
| libsrtp2 | BSD-3-Clause | 保留版权声明 |
| FFmpeg（运行时按 PATH 调用，不随 Python 包分发） | LGPL-2.1+ / **GPL-2.0+（若启用 --enable-gpl）** | 交付时若随镜像/整机分发，必须选用 LGPL 构建，或提供 GPL 构建对应源码获取方式（如 Debian 源站） |

## 四、字体

本仓库**不分发任何字体文件**。运行期使用部署环境自备字体：

| 字体 | 许可 | 说明 |
|---|---|---|
| Noto Sans CJK / 思源黑体 | SIL OFL 1.1 | 推荐；可自由嵌入与再分发（保留 OFL 声明、不得单独售卖字体） |
| 文泉驿正黑 | GPL-2.0 + 字体例外 | 可随软件使用，字体文件本身仍受 GPL 约束 |
| 微软雅黑 / 中易黑体（SimHei） | 商业授权 | **不得随产品分发**；仅当部署方自身已获授权时可由系统已安装字体提供 |
| ~~`static/fonts/tsimhei.ttf`~~ | ~~商业字体~~ | **已删除** |

## 五、数据集与训练来源说明

- COCO 数据集：图像来自 Flickr 等来源、标注为 CC-BY 4.0，各图像原始许可不一；使用官方预训练权重做推理通常无争议，但**再分发权重**前建议做一次数据集合规确认。
- 若对外交付自训模型，请保留训练数据来源与授权记录，便于甲方审计。

## 六、声明保留方式

交付时请随包提供：

1. 本文件（`THIRD_PARTY_NOTICES.md`）；
2. 各组件原始许可文本（`pip-licenses --with-license-file` 导出）；
3. SBOM（推荐 SPDX 或 CycloneDX 格式，可用 `syft` 生成）；
4. 修改声明：本仓库为上游 `rebucca`（MIT）的修改版本，修改内容见 `COMPLIANCE.md`。

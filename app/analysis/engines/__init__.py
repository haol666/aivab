# 官网：https://www.yuturuishi.com
# 微信：yuturuishi
# gitee开源地址：https://gitee.com/yuturuishi/rebucca
# github开源地址：https://github.com/yuturuishi/rebucca
"""统一推理引擎抽象层

每个引擎实现 BaseEngine 接口，由 EngineFactory 按 inference_engine 名分发。
所有引擎对外的 detect() 输入为 BGR frame，输出为 list[DetectionResult]，
与 CameraPipeline 兼容。

支持引擎（均为宽松许可，无 AGPL/GPL 传染）：
- onnxruntime (MIT)
- openvino    (Apache-2.0)

D-FINE(Apache-2.0) 复用上述两个后端，按 algorithm_type='dfine' 路由。
原 yolo_pytorch 引擎依赖 Ultralytics(AGPL-3.0)，已在本分支移除。
"""

from app.analysis.engines.base import BaseEngine, EngineNotAvailableError, DetectionResult
from app.analysis.engines.factory import EngineFactory

__all__ = [
    "BaseEngine",
    "EngineNotAvailableError",
    "DetectionResult",
    "EngineFactory",
]

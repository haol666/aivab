# 官网：https://www.yuturuishi.com
# 微信：yuturuishi
# gitee开源地址：https://gitee.com/yuturuishi/rebucca
# github开源地址：https://github.com/yuturuishi/rebucca
"""引擎工厂：按 inference_engine 名分发实例

注册引擎（许可证均为宽松型，无 AGPL/GPL 传染）：
- onnxruntime : OnnxRuntime (MIT)
- openvino    : OpenVINO (Apache-2.0)
- D-FINE      : 复用上述两个后端，按 algorithm_type='dfine' 路由 (Apache-2.0)

变更说明：原 yolo_pytorch 引擎依赖 Ultralytics(AGPL-3.0)，已在本分支移除。
历史配置中残留的 yolo_pytorch / yolopytorch / pytorch 会被自动降级到 onnxruntime，
但对应 .pt 权重无法被 ONNX 后端加载，需先在本地重新导出为 ONNX / OpenVINO IR。
"""

import logging

from app.analysis.engines.base import BaseEngine, EngineNotAvailableError
from app.analysis.engines.onnx_engine import OnnxEngine
from app.analysis.engines.openvino_engine import OpenVinoEngine
from app.analysis.engines.reid_onnx_engine import ReidOnnxEngine
from app.analysis.engines.dfine_engine import DfineEngine

logger = logging.getLogger("analysis.engines.factory")

_ENGINE_REGISTRY = {
    "onnxruntime": OnnxEngine,
    "onnx": OnnxEngine,
    "openvino": OpenVinoEngine,
}

# 已移除引擎的历史别名 -> 现有后端（仅用于兼容存量配置，不做 AGPL 组件回退）
_LEGACY_ALIASES = {
    "yolo_pytorch": "onnxruntime",
    "yolopytorch": "onnxruntime",
    "pytorch": "onnxruntime",
}

_DEFAULT_ENGINE = "onnxruntime"

# 设备选项按引擎分组（供前端动态下拉使用）
_DEVICE_OPTIONS = {
    "onnxruntime": [
        {"value": "cpu", "label": "CPU"},
        {"value": "cuda", "label": "CUDA (GPU)"},
    ],
    "openvino": [
        {"value": "cpu", "label": "CPU"},
        {"value": "gpu", "label": "GPU (Intel iGPU/dGPU)"},
    ],
}


def _ort_cuda_available():
    """ONNX Runtime 是否具备 CUDA 执行提供器。"""
    try:
        import onnxruntime as ort
        return "CUDAExecutionProvider" in ort.get_available_providers()
    except Exception:
        return False


def _normalize_engine(engine_name):
    """历史别名归一到现有引擎名。"""
    name = (engine_name or "").strip().lower()
    if name in _LEGACY_ALIASES:
        target = _LEGACY_ALIASES[name]
        logger.warning("引擎 %s 依赖 AGPL 组件已移除，自动降级为 %s", name, target)
        return target
    return name


def list_engines():
    """返回所有注册引擎的可用性信息"""
    out = []
    seen = set()
    for name, cls in _ENGINE_REGISTRY.items():
        if name in ("onnx",):
            continue
        if name in seen:
            continue
        seen.add(name)
        try:
            available = cls.is_available()
            version = cls.version() if available else None
        except Exception as e:
            available = False
            version = None
            logger.warning("list_engines %s err: %s", name, e)
        item = {
            "name": name,
            "available": available,
            "version": version,
            "devices": _DEVICE_OPTIONS.get(name, _DEVICE_OPTIONS[_DEFAULT_ENGINE]),
        }
        if name == "onnxruntime" and available:
            item["cuda_available"] = _ort_cuda_available()
        out.append(item)
    return out


def device_options(engine_name):
    return _DEVICE_OPTIONS.get(
        _normalize_engine(engine_name), _DEVICE_OPTIONS[_DEFAULT_ENGINE]
    )


class EngineFactory(object):

    @staticmethod
    def create(engine_name, **kwargs):
        task_type = (kwargs.get("task_type") or "detect").lower()
        algo_type = (kwargs.get("algorithm_type") or "yolo8").lower()
        engine_name = _normalize_engine(engine_name)

        # D-FINE：复用 onnxruntime / openvino 两个 Python 推理引擎名，按算法类型路由到专用引擎
        if algo_type == "dfine":
            eng = (engine_name or "").lower()
            if eng in ("onnxruntime", "onnx"):
                backend = "onnxruntime"
            elif eng in ("openvino",):
                backend = "openvino"
            else:
                raise EngineNotAvailableError(
                    "D-FINE 仅支持 onnxruntime / openvino 推理引擎，收到: %s" % engine_name)
            return DfineEngine(backend=backend, **kwargs)

        if task_type == "reid":
            eng = (engine_name or "").lower()
            if eng not in ("onnxruntime", "onnx"):
                raise EngineNotAvailableError("ReID models only support onnxruntime")
            if not ReidOnnxEngine.is_available():
                raise EngineNotAvailableError("reid onnxruntime not installed")
            return ReidOnnxEngine(**kwargs)

        cls = _ENGINE_REGISTRY.get((engine_name or "").lower())
        if cls is None:
            raise EngineNotAvailableError("unknown engine: %s" % engine_name)
        if not cls.is_available():
            raise EngineNotAvailableError("engine %s not installed" % engine_name)
        return cls(**kwargs)

    @staticmethod
    def is_available(engine_name):
        cls = _ENGINE_REGISTRY.get(_normalize_engine(engine_name))
        return bool(cls and cls.is_available())

    @staticmethod
    def list_engines():
        return list_engines()

    @staticmethod
    def device_options(engine_name):
        return device_options(engine_name)

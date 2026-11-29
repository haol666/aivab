# 官网：https://www.yuturuishi.com
# 微信：yuturuishi
# gitee开源地址：https://gitee.com/yuturuishi/rebucca
# github开源地址：https://github.com/yuturuishi/rebucca
"""ZLMediaKit (rebucca_zlm) 进程管理 — 启动/停止/重启/状态查询。"""
import logging
import os
import platform
import struct
import subprocess
import sys
import threading
import time

logger = logging.getLogger("utils.media_server")

_MANAGER = None
_LOCK = threading.Lock()


class MediaServerManager(object):
    def __init__(self):
        self._proc = None
        self._lock = threading.RLock()

    @staticmethod
    def _platform_defaults():
        """按当前操作系统给出 bin 目录默认值。

        config.json 出厂值 mediaStartPath 是 Windows 路径（zlm\\bin.x86.windows10\\...），
        在 Linux / 容器里会导致媒体服务永远起不来，故此处做平台回落。
        """
        try:
            from django.conf import settings
            base = str(getattr(settings, "BASE_DIR", "") or "")
        except Exception:
            base = ""
        if not base:
            base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        if sys.platform == "win32":
            d = os.path.join(base, "zlm", "bin.x86.windows10")
            return os.path.join(d, "rebucca_zlm.exe"), os.path.join(d, "config.ini")
        machine = (platform.machine() or "").lower()
        if machine in ("aarch64", "arm64"):
            order = ("bin.arm.gcc9.4", "bin.x86.gcc9.4")
        else:
            order = ("bin.x86.gcc9.4", "bin.arm.gcc9.4")
        for sub in order:
            d = os.path.join(base, "zlm", sub)
            exe = os.path.join(d, "rebucca_zlm")
            if os.path.isfile(exe):
                return exe, os.path.join(d, "config.ini")
        d = os.path.join(base, "zlm", "bin.x86.gcc9.4")
        return os.path.join(d, "rebucca_zlm"), os.path.join(d, "config.ini")

    @staticmethod
    def _exe_usable(exe):
        """当前平台能否真正执行该文件。

        注意：仓库里同时存在 Windows 版 bin.x86.windows10/rebucca_zlm.exe，
        在 Linux 上 os.path.isfile() 为 True 但无法执行（PE 文件），
        因此必须按平台排除 .exe 等非本平台产物。
        """
        if not exe or not os.path.isfile(exe):
            return False
        if sys.platform == "win32":
            return True
        if exe.lower().endswith((".exe", ".bat", ".cmd", ".ps1")):
            return False
        if not os.access(exe, os.X_OK):
            return False
        return MediaServerManager._elf_matches_host(exe)

    _ELF_MACHINE_IDS = {
        "x86_64": 62, "amd64": 62,
        "aarch64": 183, "arm64": 183,
        "armv7l": 40, "armv6l": 40,
        "i686": 3, "i386": 3,
    }

    @staticmethod
    def _elf_matches_host(path):
        """ELF 的目标架构是否与当前主机一致；非 ELF（脚本/shell）一律放行。"""
        try:
            with open(path, "rb") as f:
                hdr = f.read(20)
        except Exception:
            return False
        if len(hdr) < 20 or hdr[:4] != b"\x7fELF":
            return True
        try:
            endian = "<" if hdr[5] == 1 else ">"
            machine = struct.unpack(endian + "H", hdr[18:20])[0]
        except Exception:
            return True
        want = MediaServerManager._ELF_MACHINE_IDS.get((platform.machine() or "").lower())
        if want is None:
            return True
        return machine == want

    def _resolve_platform_defaults(self, exe, cfg):
        d_exe, d_cfg = self._platform_defaults()
        if not self._exe_usable(exe) and self._exe_usable(d_exe):
            logger.warning("mediaStartPath=%r 在当前平台不可用，回落到默认 %s", exe or "(空)", d_exe)
            exe = d_exe
            # exe 换目录后，配置文件同目录优先，避免 exe 与 config 跨平台混用
            if os.path.isfile(d_cfg):
                cfg = d_cfg
        if not (cfg and os.path.isfile(cfg)) and os.path.isfile(d_cfg):
            cfg = d_cfg
        return exe, cfg

    def _paths(self):
        from app.utils.GlobalUtils import g_config
        exe = getattr(g_config, "mediaStartPath", "") or ""
        cfg = getattr(g_config, "mediaStartConfigPath", "") or ""
        return self._resolve_platform_defaults(exe, cfg)

    def api_alive(self):
        try:
            from app.utils.GlobalUtils import g_zlm
            ok, _msg, _data = g_zlm.getThreadsLoad()
            return bool(ok)
        except Exception as e:
            logger.debug("api_alive: %s", e)
            return False

    def managed_pid(self):
        with self._lock:
            if self._proc is None:
                return None
            if self._proc.poll() is None:
                return self._proc.pid
            self._proc = None
            return None

    def status(self):
        exe, cfg = self._paths()
        pid = self.managed_pid()
        api_ok = self.api_alive()
        return {
            "running": api_ok,
            "api_ok": api_ok,
            "managed": pid is not None,
            "pid": pid or 0,
            "exe": exe,
            "config": cfg,
            "exe_exists": bool(exe and os.path.isfile(exe)),
            "config_exists": bool(cfg and os.path.isfile(cfg)),
        }

    def start(self):
        exe, cfg = self._paths()
        if not exe or not os.path.isfile(exe):
            return False, "mediaStartPath 无效或文件不存在: %s" % (exe or "(空)")
        if not cfg or not os.path.isfile(cfg):
            return False, "mediaStartConfigPath 无效或文件不存在: %s" % (cfg or "(空)")
        if self.api_alive():
            return True, "流媒体服务已在运行"

        work_dir = os.path.dirname(exe) or str(os.getcwd())
        cmd = [exe, "-c", cfg]
        logger.info("启动 ZLM: %s", " ".join(cmd))
        try:
            kwargs = {"cwd": work_dir, "stdout": subprocess.DEVNULL, "stderr": subprocess.DEVNULL}
            if sys.platform == "win32":
                kwargs["creationflags"] = getattr(subprocess, "CREATE_NO_WINDOW", 0)
            else:
                kwargs["start_new_session"] = True
            with self._lock:
                self._proc = subprocess.Popen(cmd, **kwargs)
            for _ in range(30):
                time.sleep(0.2)
                if self.api_alive():
                    return True, "流媒体服务已启动 (pid=%s)" % self._proc.pid
            return False, "进程已拉起但 API 未响应，请检查端口与 config.ini"
        except Exception as e:
            logger.exception("启动 ZLM 失败")
            return False, str(e)

    def _kill_by_image(self, exe):
        if not exe:
            return
        name = os.path.basename(exe)
        try:
            if sys.platform == "win32":
                subprocess.run(
                    ["taskkill", "/F", "/IM", name],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
                )
            else:
                subprocess.run(
                    ["pkill", "-f", exe],
                    stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=10,
                )
        except Exception as e:
            logger.warning("kill_by_image %s: %s", name, e)

    def stop(self):
        exe, _cfg = self._paths()
        with self._lock:
            proc = self._proc
            if proc is not None and proc.poll() is None:
                try:
                    proc.terminate()
                    proc.wait(timeout=5)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                self._proc = None

        if self.api_alive():
            self._kill_by_image(exe)
            time.sleep(0.5)

        if self.api_alive():
            return False, "流媒体服务仍在运行，请检查是否有其他进程占用"
        return True, "流媒体服务已停止"

    def restart(self):
        ok, msg = self.stop()
        if not ok and self.api_alive():
            return False, msg
        time.sleep(0.8)
        return self.start()


def get_media_server_manager():
    global _MANAGER
    with _LOCK:
        if _MANAGER is None:
            _MANAGER = MediaServerManager()
        return _MANAGER

"""SCIG desktop shell.

A native Qt window backed by the same FastAPI evidence engine and bundled web
workbench.  Everything runs on 127.0.0.1 from the packaged executable; the
SQLite database and browser profile live under the user's application-data
directory.
"""

from __future__ import annotations

import argparse
import ctypes
import html
import json
import logging
import os
import socket
import sys
import tempfile
import threading
import time
import traceback
import urllib.error
import urllib.request
from http.cookiejar import CookieJar
from pathlib import Path

ROOT = (
    Path(sys._MEIPASS)
    if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None)
    else Path(__file__).resolve().parents[1]
)
if not getattr(sys, "frozen", False) and str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

if sys.platform == "win32":
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            "SCIG.ZhigouEngine.Desktop.1"
        )
    except Exception:
        pass

from PySide6.QtCore import QCoreApplication, QPoint, QSettings, QStandardPaths, QTimer, QUrl
from PySide6.QtGui import QAction, QColor, QDesktopServices, QIcon, QKeySequence
from PySide6.QtWebEngineCore import (
    QWebEngineDownloadRequest,
    QWebEnginePage,
    QWebEngineProfile,
    QWebEngineSettings,
)
from PySide6.QtWebEngineWidgets import QWebEngineView
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QMainWindow,
    QMessageBox,
)

from desktop import __version__
from desktop.backend import build_desktop_runtime
from zhi_engine.runtime_config import admin_seed_settings


APP_NAME = "知构引擎"
APP_TITLE = "知构引擎 · 科研决策工作台"
APP_ORG = "SCIG"
APP_ID = "ZhigouEngine"
BACKEND_START_TIMEOUT_SECONDS = 35
PAGE_START_TIMEOUT_SECONDS = 45


def _resource_path(*parts: str) -> Path:
    base = Path(sys._MEIPASS) if getattr(sys, "frozen", False) and getattr(sys, "_MEIPASS", None) else ROOT
    return base.joinpath(*parts)


def _configure_logging(data_dir: Path, smoke: bool) -> Path:
    log_dir = data_dir / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    log_path = log_dir / "desktop.log"
    handlers: list[logging.Handler] = [logging.FileHandler(log_path, encoding="utf-8")]
    if (smoke or not getattr(sys, "frozen", False)) and sys.stderr is not None:
        handlers.append(logging.StreamHandler())
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=handlers,
        force=True,
    )
    return log_path


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def _http_json(url: str, *, timeout: float = 1.0, payload: dict | None = None, opener=None, headers=None) -> tuple[int, dict]:
    data = None if payload is None else json.dumps(payload).encode("utf-8")
    request_headers = {"User-Agent": "SCIG-Desktop"}
    if payload is not None:
        request_headers["Content-Type"] = "application/json"
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, data=data, headers=request_headers, method="POST" if payload is not None else "GET")
    active_opener = opener or urllib.request.build_opener()
    with active_opener.open(request, timeout=timeout) as response:
        body = response.read().decode("utf-8")
        return response.status, json.loads(body) if body else {}


def _loading_html() -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(APP_NAME)}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  html, body {{ height: 100%; margin: 0; }}
  body {{
    display: grid;
    place-items: center;
    color: #1b2923;
    background:
      radial-gradient(70% 62% at 74% 30%, rgba(196, 154, 92, 0.16), transparent 64%),
      radial-gradient(80% 70% at 20% 15%, rgba(126, 158, 120, 0.20), transparent 62%),
      #f2eee5;
    font-family: "Noto Serif SC", "Source Han Serif SC", "Songti SC", "STSong", "SimSun", serif;
  }}
  .stage {{ display: grid; justify-items: center; gap: 24px; padding: 40px; text-align: center; }}
  .mark {{
    display: grid; place-items: center; width: 74px; height: 74px;
    color: #f8f3e6; font-size: 32px; font-weight: 700;
    background: linear-gradient(150deg, #1f5140, #12372b);
    border: 1px solid rgba(217, 183, 115, 0.55);
    border-radius: 50%;
    box-shadow: 0 22px 44px -24px rgba(11, 30, 23, 0.72), inset 0 0 0 5px rgba(255,255,255,0.04);
  }}
  h1 {{ margin: 0; font-size: clamp(42px, 7vw, 66px); font-weight: 600; letter-spacing: 0.06em; line-height: 1.2; }}
  h1::after {{ display: inline-block; width: 0.12em; height: 0.12em; margin-left: 0.12em; vertical-align: 0.1em; content: ""; background: #a27337; border-radius: 50%; }}
  p {{ margin: 0; color: #4d5d54; font-family: "Aptos", "Segoe UI", "Microsoft YaHei", sans-serif; font-size: 13px; line-height: 1.8; }}
  .progress {{ width: 190px; height: 2px; overflow: hidden; background: rgba(29, 90, 70, 0.14); border-radius: 99px; }}
  .progress i {{ display: block; width: 40%; height: 100%; background: #1d5a46; border-radius: inherit; animation: slide 1.35s ease-in-out infinite; }}
  .meta {{ color: #7f887f; font-family: "Cascadia Code", Consolas, monospace; font-size: 10px; letter-spacing: 0.08em; }}
  @keyframes slide {{ 0% {{ transform: translateX(-130%); }} 100% {{ transform: translateX(340%); }} }}
  @media (prefers-reduced-motion: reduce) {{ .progress i {{ animation: none; width: 100%; opacity: 0.55; }} }}
</style>
</head>
<body>
  <main class="stage">
    <div class="mark" aria-hidden="true">知</div>
    <div>
      <h1>{html.escape(APP_NAME)}</h1>
      <p style="margin-top: 14px;">正在启动本地分析引擎，准备证据决策工作台…</p>
    </div>
    <div class="progress" aria-hidden="true"><i></i></div>
    <div class="meta">SCIG DESKTOP v{html.escape(__version__)} · LOCAL WORKBENCH</div>
  </main>
</body>
</html>"""


def _error_html(title: str, detail: str, log_path: Path) -> str:
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<title>{html.escape(title)}</title>
<style>
  :root {{ color-scheme: light; }}
  * {{ box-sizing: border-box; }}
  html, body {{ min-height: 100%; margin: 0; }}
  body {{ display: grid; place-items: center; padding: 40px; color: #1b2923; background: #f2eee5; font-family: "Aptos", "Segoe UI", "Microsoft YaHei", sans-serif; }}
  main {{ max-width: 620px; }}
  .eyebrow {{ color: #8f5f2c; font: 600 11px/1.5 "Cascadia Code", Consolas, monospace; letter-spacing: 0.12em; }}
  h1 {{ margin: 10px 0 14px; font-family: "Noto Serif SC", "Songti SC", "SimSun", serif; font-size: 32px; font-weight: 600; }}
  p {{ color: #4d5d54; font-size: 14px; line-height: 1.9; }}
  code {{ display: block; padding: 11px 13px; margin-top: 14px; color: #34443c; font: 11px/1.7 "Cascadia Code", Consolas, monospace; word-break: break-all; background: #f7f4ec; border: 1px solid #e1dbce; border-radius: 8px; }}
</style>
</head>
<body>
  <main>
    <div class="eyebrow">SCIG DESKTOP · 启动检查</div>
    <h1>{html.escape(title)}</h1>
    <p>{html.escape(detail)}</p>
    <p>可关闭后重试；若问题持续，请查看日志：</p>
    <code>{html.escape(str(log_path))}</code>
  </main>
</body>
</html>"""


class LocalPage(QWebEnginePage):
    """Keep navigation inside the local workbench; open other links externally."""

    def __init__(self, profile: QWebEngineProfile, base_url: str, parent=None) -> None:
        super().__init__(profile, parent)
        base = QUrl(base_url)
        self._origin = (base.scheme(), base.host(), base.port())

    def _is_local(self, url: QUrl) -> bool:
        return (url.scheme(), url.host(), url.port()) == self._origin

    def acceptNavigationRequest(self, url, nav_type, is_main_frame) -> bool:
        target = url if isinstance(url, QUrl) else QUrl(str(url))
        if target.scheme() in {"http", "https"} and not self._is_local(target):
            QDesktopServices.openUrl(target)
            return False
        return super().acceptNavigationRequest(target, nav_type, is_main_frame)

    def createWindow(self, _window_type):
        return None


class DesktopWindow(QMainWindow):
    def __init__(
        self,
        app: QApplication,
        data_dir: Path,
        base_url: str,
        server,
        server_thread: threading.Thread,
        log_path: Path,
        *,
        smoke: bool = False,
    ) -> None:
        super().__init__()
        self.app = app
        self.data_dir = data_dir
        self.base_url = base_url.rstrip("/") + "/"
        self.server = server
        self.server_thread = server_thread
        self.log_path = log_path
        self.smoke = smoke
        self._backend_ready = False
        self._app_load_started = False
        self._web_ready = False
        self._smoke_finished = False
        self._stopped = False
        self._smoke_api: dict = {}
        self._settings = QSettings(APP_ORG, APP_ID) if not smoke else None

        self.setWindowTitle(APP_TITLE)
        icon_path = _resource_path("desktop", "assets", "app.ico")
        if not icon_path.exists():
            icon_path = _resource_path("static", "assets", "favicon.png")
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        storage_dir = data_dir / "webengine"
        storage_dir.mkdir(parents=True, exist_ok=True)
        self.profile = QWebEngineProfile("SCIGDesktop", self)
        self.profile.setPersistentStoragePath(str(storage_dir / "profile"))
        self.profile.setCachePath(str(storage_dir / "cache"))
        self.profile.setPersistentCookiesPolicy(
            QWebEngineProfile.PersistentCookiesPolicy.ForcePersistentCookies
        )
        self.profile.setHttpCacheType(QWebEngineProfile.HttpCacheType.DiskHttpCache)
        downloads_dir = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.DownloadLocation
        ) or str(Path.home())
        self.profile.setDownloadPath(downloads_dir)
        self.profile.downloadRequested.connect(self._on_download_requested)

        self.view = QWebEngineView(self)
        self.page = LocalPage(self.profile, self.base_url, self.view)
        self.view.setPage(self.page)
        if hasattr(self.page, "setBackgroundColor"):
            self.page.setBackgroundColor(QColor("#f2eee5"))
        settings = self.page.settings()
        for attribute in (
            QWebEngineSettings.WebAttribute.JavascriptEnabled,
            QWebEngineSettings.WebAttribute.LocalStorageEnabled,
            QWebEngineSettings.WebAttribute.FullScreenSupportEnabled,
            QWebEngineSettings.WebAttribute.WebGLEnabled,
        ):
            settings.setAttribute(attribute, True)

        self.setCentralWidget(self.view)
        self._build_menu()
        self._apply_geometry()
        self.view.loadFinished.connect(self._on_load_finished)
        self.view.titleChanged.connect(self._on_title_changed)
        self._show_loading()
        self._ready_timer = QTimer(self)
        self._ready_timer.setInterval(120)
        self._ready_timer.timeout.connect(self._check_backend)
        self._deadline = time.monotonic() + BACKEND_START_TIMEOUT_SECONDS
        self._ready_timer.start()
        self._page_timer = QTimer(self)
        self._page_timer.setSingleShot(True)
        self._page_timer.timeout.connect(self._check_page_timeout)
        self.setMinimumSize(960, 640)
        if smoke:
            self.show()

    # -- window chrome -----------------------------------------------------------

    def _apply_geometry(self) -> None:
        if self._settings is not None:
            saved = self._settings.value("windowGeometry")
            if saved and self.restoreGeometry(saved):
                frame = self.frameGeometry()
                title_point = frame.topLeft() + QPoint(40, 20)
                visible = any(
                    screen.availableGeometry().contains(title_point)
                    and frame.width() >= 900
                    and frame.height() >= 620
                    for screen in QApplication.screens()
                )
                if visible:
                    return
        screen = QApplication.primaryScreen()
        if screen is None:
            self.resize(1280, 860)
            return
        available = screen.availableGeometry()
        width = max(980, min(1520, int(available.width() * 0.94)))
        height = max(680, min(980, int(available.height() * 0.94)))
        self.resize(min(width, available.width()), min(height, available.height()))
        self.move(
            available.x() + (available.width() - self.width()) // 2,
            available.y() + (available.height() - self.height()) // 2,
        )

    def _build_menu(self) -> None:
        menu_bar = self.menuBar()
        file_menu = menu_bar.addMenu("文件")
        open_data = QAction("打开数据目录", self)
        open_data.triggered.connect(
            lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.data_dir)))
        )
        file_menu.addAction(open_data)
        file_menu.addSeparator()
        quit_action = QAction("退出", self)
        quit_action.setShortcut(QKeySequence("Ctrl+Q"))
        quit_action.triggered.connect(self.close)
        file_menu.addAction(quit_action)

        view_menu = menu_bar.addMenu("视图")
        reload_action = QAction("重新加载", self)
        reload_action.setShortcut(QKeySequence("Ctrl+R"))
        reload_action.triggered.connect(self.view.reload)
        view_menu.addAction(reload_action)
        fullscreen_action = QAction("切换全屏", self)
        fullscreen_action.setShortcut(QKeySequence("F11"))
        fullscreen_action.triggered.connect(self._toggle_fullscreen)
        view_menu.addAction(fullscreen_action)

        help_menu = menu_bar.addMenu("帮助")
        about_action = QAction(f"关于 {APP_NAME}", self)
        about_action.triggered.connect(self._show_about)
        help_menu.addAction(about_action)

    def _toggle_fullscreen(self) -> None:
        if self.isFullScreen():
            self.showNormal()
        else:
            self.showFullScreen()

    def _show_about(self) -> None:
        QMessageBox.about(
            self,
            f"关于 {APP_NAME}",
            f"<h3>{html.escape(APP_NAME)}</h3>"
            f"<p>科研决策工作台 · 桌面离线版 {html.escape(__version__)}</p>"
            "<p>物理约束、证据门控、开放集判断和下一实验设计全部在本机运行。</p>"
            f"<p>本地数据目录：<br><code>{html.escape(str(self.data_dir))}</code></p>",
        )

    # -- startup and navigation --------------------------------------------------

    def _show_loading(self) -> None:
        self._app_load_started = False
        self.view.setHtml(_loading_html())

    def _check_backend(self) -> None:
        if self._backend_ready:
            return
        if not self.server_thread.is_alive():
            self._show_startup_error(
                "本地分析引擎未能启动",
                "启动过程中发生异常。请关闭程序后重试，或查看日志了解细节。",
            )
            return
        try:
            status, _payload = _http_json(self.base_url + "api/health", timeout=0.8)
            if status == 200:
                self._backend_ready = True
                self._ready_timer.stop()
                self._load_app()
                return
        except Exception:
            pass
        if time.monotonic() > self._deadline:
            self._show_startup_error(
                "本地分析引擎启动超时",
                "服务没有在预期时间内就绪。请检查系统安全软件是否拦截了本地回环端口，或查看日志。",
            )

    def _load_app(self) -> None:
        self._app_load_started = True
        self._page_timer.start(PAGE_START_TIMEOUT_SECONDS * 1000)
        self.view.load(QUrl(self.base_url))

    def _check_page_timeout(self) -> None:
        if self._web_ready:
            return
        self._show_startup_error(
            "工作台页面加载超时",
            "本地服务已经启动，但桌面界面未能在预期时间内完成加载。请重试或查看日志。",
        )

    def _on_title_changed(self, title: str) -> None:
        if title:
            self.setWindowTitle(title)

    def _on_load_finished(self, ok: bool) -> None:
        if not self._app_load_started:
            return
        current_url = self.view.url().toString()
        if not current_url.startswith(self.base_url):
            return
        if not ok:
            self._show_startup_error(
                "工作台页面加载失败",
                "本地服务已启动，但界面未能加载。请关闭后重试，或查看日志。",
            )
            return
        if self._web_ready:
            return
        self._page_timer.stop()
        self._web_ready = True
        if self.smoke:
            QTimer.singleShot(1100, self._run_smoke_checks)

    def _show_startup_error(self, title: str, detail: str) -> None:
        self._ready_timer.stop()
        self._app_load_started = False
        logging.error("%s：%s", title, detail)
        self.view.setHtml(_error_html(title, detail, self.log_path))
        self.setWindowTitle(APP_TITLE)
        if self.smoke:
            self._finish_smoke({"ok": False, "error": title, "detail": detail}, 1)

    # -- downloads and shutdown --------------------------------------------------

    def _on_download_requested(self, item: QWebEngineDownloadRequest) -> None:
        suggested = item.downloadFileName() or item.suggestedFileName() or "scig-download"
        base_dir = self.profile.downloadPath() or str(Path.home())
        target, _selected = QFileDialog.getSaveFileName(
            self,
            "保存导出文件",
            str(Path(base_dir) / suggested),
        )
        if not target:
            item.cancel()
            return
        destination = Path(target)
        item.setDownloadDirectory(str(destination.parent))
        item.setDownloadFileName(destination.name)
        item.accept()

    def _stop_backend(self) -> None:
        if self._stopped:
            return
        self._stopped = True
        try:
            self.server.should_exit = True
        except Exception:
            pass
        if self.server_thread.is_alive():
            self.server_thread.join(timeout=6)
        if self.server_thread.is_alive():
            try:
                self.server.force_exit = True
            except Exception:
                pass
            self.server_thread.join(timeout=2)

    def closeEvent(self, event) -> None:
        if self._settings is not None:
            self._settings.setValue("windowGeometry", self.saveGeometry())
        self._stop_backend()
        super().closeEvent(event)

    # -- smoke-test mode ---------------------------------------------------------

    def _finish_smoke(self, report: dict, code: int) -> None:
        if self._smoke_finished:
            return
        self._smoke_finished = True
        report.setdefault("ok", code == 0)
        report.update(
            {
                "version": __version__,
                "base_url": self.base_url,
                "data_dir": str(self.data_dir),
                "log_path": str(self.log_path),
            }
        )
        report_path = Path(
            os.environ.get("ZHIGOU_SMOKE_REPORT", str(self.data_dir / "smoke-report.json"))
        )
        try:
            report_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            logging.info("Smoke report written to %s", report_path)
        except OSError:
            logging.exception("Could not write smoke report")
        if sys.stdout is not None:
            print(json.dumps(report, ensure_ascii=False), flush=True)
        self._stop_backend()
        self._smoke_finished = True
        QTimer.singleShot(80, lambda: QApplication.instance().exit(code))

    def _run_smoke_checks(self) -> None:
        settings = admin_seed_settings()
        admin_username = settings.get("username") or "admin"
        admin_password = settings.get("password") or "092421"
        report: dict = {"ok": False, "webengine_loaded": True}
        try:
            status, health = _http_json(self.base_url + "api/health", timeout=10)
            report["health"] = {
                "status": status,
                "database_mode": health.get("database_mode"),
                "auth_persistence": health.get("auth_persistence"),
                "deployment_mode": health.get("deployment_mode"),
            }
            cookie_jar = CookieJar()
            opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(cookie_jar))
            login_status, login = _http_json(
                self.base_url + "api/auth/login",
                timeout=20,
                payload={"identifier": admin_username, "password": admin_password},
                opener=opener,
            )
            user = login.get("user") or {}
            report["admin_login"] = {
                "status": login_status,
                "authenticated": login.get("authenticated"),
                "username": user.get("username"),
                "role": user.get("role"),
                "display_name": user.get("display_name"),
            }
            report["preloaded_admin"] = (
                login.get("authenticated") is True
                and user.get("username") == admin_username
                and user.get("role") == "admin"
            )
            if not report["preloaded_admin"]:
                raise RuntimeError("seeded administrator login failed")
            if health.get("database_mode") != "sqlite" or health.get("auth_persistence") is not True:
                raise RuntimeError("desktop SQLite persistence was not active")
            self._smoke_api = {
                "health_report": report["health"],
                "admin_login": report["admin_login"],
                "preloaded_admin": report["preloaded_admin"],
            }
        except Exception as exc:
            report["api_error"] = str(exc)
            logging.exception("Desktop smoke API check failed")
            self._finish_smoke(report, 1)
            return

        script = """
        (() => JSON.stringify({
          title: document.title,
          readyState: document.readyState,
          hasCover: !!document.querySelector('#coverScreen'),
          hasEnter: !!document.querySelector('#enterWorkbenchBtn'),
          hasAuthDialog: !!document.querySelector('#authDialog'),
          hasAccountButton: !!document.querySelector('#accountBtn'),
          loginLabel: document.querySelector('#loginEmail')?.closest('.auth-field')?.querySelector('span')?.textContent || null,
          sectionLinks: document.querySelectorAll('[data-section-link]').length,
          sectionIndexes: document.querySelectorAll('.side-link-index').length,
          hasFooter: !!document.querySelector('.page-footer')
        }))()
        """
        self.page.runJavaScript(script, self._on_smoke_script_result)

    def _on_smoke_script_result(self, result) -> None:
        report: dict = {"ok": False, "webengine_loaded": True, **self._smoke_api}
        try:
            page = json.loads(result) if isinstance(result, str) and result else {}
            report["page"] = page
            report["preloaded_admin"] = bool(report.get("preloaded_admin"))
            checks = {
                "has_cover": bool(page.get("hasCover")),
                "has_enter_button": bool(page.get("hasEnter")),
                "has_auth_dialog": bool(page.get("hasAuthDialog")),
                "has_account_button": bool(page.get("hasAccountButton")),
                "has_login_label": page.get("loginLabel") == "邮箱 / 管理员账号",
                "has_section_nav": page.get("sectionLinks") == 4,
                "has_section_indexes": page.get("sectionIndexes") == 4,
                "footer_removed": page.get("hasFooter") is False,
            }
            report["checks"] = checks
            report["ok"] = all(checks.values())
            screenshot = os.environ.get("ZHIGOU_SMOKE_SCREENSHOT")
            if screenshot:
                try:
                    report["screenshot_saved"] = bool(self.grab().save(screenshot))
                    report["screenshot_path"] = screenshot
                except Exception:
                    logging.exception("Could not capture desktop screenshot")
        except Exception as exc:
            report["smoke_error"] = str(exc)
            logging.exception("Desktop smoke DOM check failed")
        self._finish_smoke(report, 0 if report["ok"] else 1)


def _main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=f"{APP_NAME} 桌面版")
    parser.add_argument("--smoke-test", action="store_true", help="启动内置服务并验证桌面界面后自动退出")
    parser.add_argument("--data-dir", default=None, help="自定义本地数据目录")
    args, _unknown = parser.parse_known_args(argv)

    smoke = bool(args.smoke_test)
    smoke_report_path = os.environ.get("ZHIGOU_SMOKE_REPORT")
    smoke_screenshot_path = os.environ.get("ZHIGOU_SMOKE_SCREENSHOT")
    if smoke:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        flags = os.environ.get("QTWEBENGINE_CHROMIUM_FLAGS", "")
        for flag in ("--disable-gpu", "--no-sandbox"):
            if flag not in flags:
                flags = f"{flags} {flag}".strip()
        os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = flags
        os.environ["DEEPSEEK_API_KEY"] = ""
        os.environ["ZHIGOU_REQUIRE_DEEPSEEK"] = "false"

    QCoreApplication.setOrganizationName(APP_ORG)
    QCoreApplication.setOrganizationDomain("scig.local")
    QCoreApplication.setApplicationName(APP_ID)
    QCoreApplication.setApplicationVersion(__version__)

    app = QApplication([sys.argv[0]])
    app.setApplicationDisplayName(APP_NAME)
    app.setApplicationName(APP_ID)
    app.setOrganizationName(APP_ORG)
    app.setWindowIcon(
        QIcon(str(_resource_path("desktop", "assets", "app.ico")))
        if _resource_path("desktop", "assets", "app.ico").exists()
        else QIcon(str(_resource_path("static", "assets", "favicon.png")))
    )

    data_dir_value = args.data_dir or os.environ.get("ZHIGOU_DESKTOP_DATA_DIR")
    if smoke and not data_dir_value:
        data_dir_value = tempfile.mkdtemp(prefix="scig-desktop-smoke-")
    if data_dir_value:
        data_dir = Path(data_dir_value).expanduser().resolve()
    else:
        app_data = QStandardPaths.writableLocation(
            QStandardPaths.StandardLocation.AppDataLocation
        )
        data_dir = Path(app_data) if app_data else Path.home() / ".scig"
    data_dir.mkdir(parents=True, exist_ok=True)
    log_path = _configure_logging(data_dir, smoke)
    logging.info("Starting %s desktop %s; data=%s", APP_NAME, __version__, data_dir)

    if smoke and smoke_report_path:
        logging.info("Smoke report path: %s", smoke_report_path)
    if smoke and smoke_screenshot_path:
        logging.info("Smoke screenshot path: %s", smoke_screenshot_path)

    server = None
    server_thread = None
    try:
        import uvicorn

        import backend.server as server_module
        from desktop.backend import build_desktop_runtime as build_runtime

        database_path = data_dir / "scig.sqlite3"
        runtime = build_runtime(database_path)
        server_module._runtime = runtime
        port = _free_port()
        base_url = f"http://127.0.0.1:{port}/"
        config = uvicorn.Config(
            server_module.app,
            host="127.0.0.1",
            port=port,
            log_level="warning",
            access_log=False,
            log_config=None,
            lifespan="off",
        )
        server = uvicorn.Server(config)
        server_thread = threading.Thread(
            target=server.run, name="scig-desktop-backend", daemon=True
        )
        server_thread.start()
        window = DesktopWindow(
            app,
            data_dir,
            base_url,
            server,
            server_thread,
            log_path,
            smoke=smoke,
        )
        window.show()
        return int(app.exec())
    except Exception as exc:
        logging.exception("Desktop startup failed")
        if smoke:
            report = {
                "ok": False,
                "error": "desktop_start_failed",
                "detail": str(exc),
                "version": __version__,
                "data_dir": str(data_dir),
                "log_path": str(log_path),
            }
            target = Path(smoke_report_path or (data_dir / "smoke-report.json"))
            try:
                target.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
            except OSError:
                pass
            if sys.stdout is not None:
                print(json.dumps(report, ensure_ascii=False), flush=True)
            return 1
        QMessageBox.critical(
            None,
            APP_NAME,
            f"启动失败：{exc}\n\n日志位置：\n{log_path}",
        )
        return 1
    finally:
        if server is not None:
            try:
                server.should_exit = True
            except Exception:
                pass
        if server_thread is not None and server_thread.is_alive():
            server_thread.join(timeout=4)
        logging.info("Desktop process exiting")


if __name__ == "__main__":
    raise SystemExit(_main())

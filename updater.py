# -*- coding: utf-8 -*-
"""
Auto-updater via GitHub Releases para o Capturador de Notas e DANFE.
Verifica a última release pública, baixa o novo .exe com progresso
e substitui/reinicia o executável em execução no Windows.
"""
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
from typing import Any, Dict, Optional, Tuple

import requests

import config

_UPDATE_LOCK = threading.Lock()
_UPDATE_STATE: Dict[str, Any] = {
    "status": "idle",        # idle | checking | downloading | ready_to_restart | error
    "progress": 0,           # 0..100
    "downloaded_bytes": 0,
    "total_bytes": 0,
    "message": "",
    "error": "",
    "target_version": "",
    "temp_path": "",
}


def parse_version(tag: str) -> Tuple[int, ...]:
    """Converte tags como 'v2.1.3' ou '2.2.0' em tupla numérica comparável."""
    cleaned = str(tag or "").strip().lstrip("vV")
    nums = re.findall(r"\d+", cleaned)
    if not nums:
        return (0, 0, 0)
    parts = [int(n) for n in nums[:4]]
    while len(parts) < 3:
        parts.append(0)
    return tuple(parts)


def is_newer_version(remote_tag: str, local_version: Optional[str] = None) -> bool:
    """Retorna True se remote_tag for estritamente maior que local_version."""
    local = local_version or config.APP_VERSION
    return parse_version(remote_tag) > parse_version(local)


def _selecionar_asset_exe(assets: list) -> Optional[Dict[str, Any]]:
    """Encontra o asset .exe principal da release."""
    if not assets:
        return None
    alvo = config.EXE_ASSET_NAME.lower()
    for a in assets:
        if str(a.get("name", "")).lower() == alvo:
            return a
    for a in assets:
        if str(a.get("name", "")).lower().endswith(".exe"):
            return a
    return None


def verificar_atualizacao(timeout: float = 6.0) -> Dict[str, Any]:
    """Consulta a última release no GitHub e compara com config.APP_VERSION."""
    url = f"https://api.github.com/repos/{config.GITHUB_REPO}/releases/latest"
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": f"CapturadorNotas/{config.APP_VERSION}",
    }
    try:
        resp = requests.get(url, headers=headers, timeout=timeout)
        if resp.status_code == 404:
            return {
                "ok": True,
                "has_update": False,
                "current_version": config.APP_VERSION,
                "latest_version": config.APP_VERSION,
                "message": "Nenhuma release publicada encontrada.",
            }
        resp.raise_for_status()
        data = resp.json() or {}
        tag = str(data.get("tag_name") or "").strip()
        latest_clean = tag.lstrip("vV") or config.APP_VERSION
        asset = _selecionar_asset_exe(data.get("assets") or [])
        has_update = is_newer_version(tag, config.APP_VERSION) and asset is not None
        return {
            "ok": True,
            "has_update": has_update,
            "current_version": config.APP_VERSION,
            "latest_version": latest_clean,
            "tag_name": tag,
            "release_name": str(data.get("name") or tag or f"v{latest_clean}"),
            "notes": str(data.get("body") or "").strip(),
            "html_url": str(data.get("html_url") or ""),
            "published_at": str(data.get("published_at") or ""),
            "download_url": str(asset.get("browser_download_url") or "") if asset else "",
            "asset_name": str(asset.get("name") or config.EXE_ASSET_NAME) if asset else "",
            "asset_size": int(asset.get("size") or 0) if asset else 0,
            "is_frozen": bool(getattr(sys, "frozen", False)),
        }
    except Exception as exc:
        return {
            "ok": False,
            "has_update": False,
            "current_version": config.APP_VERSION,
            "error": f"Não foi possível verificar atualizações: {exc}",
        }


def obter_status_atualizacao() -> Dict[str, Any]:
    with _UPDATE_LOCK:
        return dict(_UPDATE_STATE)


def _set_state(**kwargs: Any) -> None:
    with _UPDATE_LOCK:
        _UPDATE_STATE.update(kwargs)


def _criar_script_substituicao(temp_exe: str, target_exe: str, pid: int) -> str:
    """Cria um .bat temporário que espera o app fechar, substitui o .exe e reinicia."""
    bat_path = os.path.join(tempfile.gettempdir(), f"atualizar_capturador_{pid}.bat")
    # Escapa caminhos com aspas duplas; delay curto e loop esperando o PID encerrar.
    conteudo = f"""@echo off
chcp 65001 >nul
set "PID={pid}"
set "SRC={temp_exe}"
set "DST={target_exe}"

:WAIT_LOOP
tasklist /FI "PID eq %PID%" 2>nul | find "%PID%" >nul
if not errorlevel 1 (
    timeout /t 1 /nobreak >nul
    goto WAIT_LOOP
)

timeout /t 1 /nobreak >nul

set /a TENTATIVAS=0
:COPY_LOOP
copy /Y "%SRC%" "%DST%" >nul 2>&1
if errorlevel 1 (
    set /a TENTATIVAS+=1
    if %TENTATIVAS% GEQ 15 goto CLEANUP
    timeout /t 1 /nobreak >nul
    goto COPY_LOOP
)

start "" "%DST%"

:CLEANUP
del /F /Q "%SRC%" >nul 2>&1
del /F /Q "%~f0" >nul 2>&1
"""
    with open(bat_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(conteudo)
    return bat_path


def _worker_download_e_aplicar(download_url: str, target_version: str, expected_size: int = 0) -> None:
    temp_exe = os.path.join(tempfile.gettempdir(), f"Capturador_Notas_update_{target_version}.exe")
    try:
        _set_state(
            status="downloading",
            progress=0,
            downloaded_bytes=0,
            total_bytes=expected_size or 0,
            message="Iniciando download da atualização...",
            error="",
            target_version=target_version,
            temp_path=temp_exe,
        )

        headers = {"User-Agent": f"CapturadorNotas/{config.APP_VERSION}"}
        with requests.get(download_url, headers=headers, stream=True, timeout=60, allow_redirects=True) as resp:
            resp.raise_for_status()
            total = int(resp.headers.get("Content-Length") or expected_size or 0)
            _set_state(total_bytes=total, message="Baixando nova versão...")

            downloaded = 0
            with open(temp_exe, "wb") as f:
                for chunk in resp.iter_content(chunk_size=1024 * 256):
                    if not chunk:
                        continue
                    f.write(chunk)
                    downloaded += len(chunk)
                    pct = int((downloaded * 100) / total) if total > 0 else 0
                    if pct > 99 and total > 0 and downloaded < total:
                        pct = 99
                    _set_state(
                        downloaded_bytes=downloaded,
                        progress=min(pct, 100),
                    )

        if not os.path.exists(temp_exe) or os.path.getsize(temp_exe) < 1024 * 1024:
            raise RuntimeError("O arquivo baixado parece incompleto ou inválido.")

        if getattr(sys, "frozen", False):
            target_exe = os.path.abspath(sys.executable)
            bat_path = _criar_script_substituicao(temp_exe, target_exe, os.getpid())
            _set_state(
                status="ready_to_restart",
                progress=100,
                message="Atualização baixada! Reiniciando aplicativo...",
            )

            def _executar_troca():
                time.sleep(1.2)
                flags = 0
                if os.name == "nt":
                    flags = subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.CREATE_NO_WINDOW
                subprocess.Popen(
                    ["cmd.exe", "/c", bat_path],
                    creationflags=flags,
                    close_fds=True,
                )
                os._exit(0)

            threading.Thread(target=_executar_troca, daemon=True).start()
        else:
            _set_state(
                status="error",
                progress=100,
                message="Download concluído (modo desenvolvimento).",
                error=(
                    f"Download salvo em: {temp_exe}. "
                    "A substituição automática funciona apenas no executável (.exe) compilado."
                ),
            )
    except Exception as exc:
        try:
            if os.path.exists(temp_exe):
                os.remove(temp_exe)
        except OSError:
            pass
        _set_state(
            status="error",
            message="",
            error=f"Falha ao atualizar: {exc}",
        )


def iniciar_atualizacao(download_url: Optional[str] = None, target_version: Optional[str] = None) -> Dict[str, Any]:
    """Dispara o download em background da última versão."""
    with _UPDATE_LOCK:
        if _UPDATE_STATE["status"] in ("downloading", "ready_to_restart"):
            return {"ok": True, "already_running": True, "state": dict(_UPDATE_STATE)}

    expected_size = 0
    if not download_url:
        info = verificar_atualizacao()
        if not info.get("ok"):
            return {"ok": False, "error": info.get("error", "Erro ao verificar atualização.")}
        if not info.get("has_update"):
            return {"ok": False, "error": "O aplicativo já está na versão mais recente."}
        download_url = info.get("download_url")
        target_version = info.get("latest_version")
        expected_size = int(info.get("asset_size") or 0)

    if not download_url:
        return {"ok": False, "error": "Nenhum arquivo .exe encontrado na última release."}

    # Segurança básica: garante que a URL pertence ao GitHub oficial do repositório
    prefixo_ok = f"https://github.com/{config.GITHUB_REPO}/"
    if not download_url.startswith(prefixo_ok):
        return {"ok": False, "error": "URL de download inválida."}

    t = threading.Thread(
        target=_worker_download_e_aplicar,
        args=(download_url, str(target_version or "nova"), expected_size),
        daemon=True,
    )
    t.start()
    return {"ok": True, "started": True}

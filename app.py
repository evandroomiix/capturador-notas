# -*- coding: utf-8 -*-
"""
Capturador de Notas Fiscais e Emissor DANFE (v2.0 Web UI) — Lojas Nordestina
Preserva 100% do backend (database.py, danfe_service.py, gerador_danfe.py, auth_icompany.py).
"""
import argparse
import io
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import webbrowser
from datetime import date, datetime

from flask import Flask, jsonify, render_template, request, send_file

import config
import database
import danfe_service
import gerador_danfe
import updater

if getattr(sys, "frozen", False):
    BASE_DIR = sys._MEIPASS
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

app = Flask(
    __name__,
    template_folder=os.path.join(BASE_DIR, "templates"),
    static_folder=os.path.join(BASE_DIR, "static"),
)

USUARIO_LOGADO = {"nome": "Operador", "filial": "00"}


def _ser_row(r: dict) -> dict:
    out = {}
    for k, v in r.items():
        if isinstance(v, (datetime, date)):
            out[k] = v.strftime("%d/%m/%Y")
        elif hasattr(v, "__float__"):
            out[k] = float(v)
        else:
            out[k] = "" if v is None else str(v).strip()
    return out


@app.route("/")
def index():
    nome = (USUARIO_LOGADO or {}).get("nome", "Operador")
    return render_template("index.html", nome_usuario=nome, app_version=config.APP_VERSION)


@app.route("/api/init")
def api_init():
    filiais = [{"id": k, "nome": f"{k} - {v['nome']}"} for k, v in config.FILIAIS.items()]
    operacoes = [{"id": k, "nome": v} for k, v in config.OPERACOES_COMPRA.items()]
    fil_padrao = str((USUARIO_LOGADO or {}).get("filial") or "00").strip().zfill(2)
    if fil_padrao not in config.FILIAIS:
        fil_padrao = "00"
    return jsonify({
        "ok": True,
        "app_version": config.APP_VERSION,
        "filiais": filiais,
        "operacoes": operacoes,
        "usuario": {
            "nome": (USUARIO_LOGADO or {}).get("nome", "Operador"),
            "filial_padrao": fil_padrao,
        },
    })


@app.route("/api/update/check")
def api_update_check():
    return jsonify(updater.verificar_atualizacao())


@app.route("/api/update/install", methods=["POST"])
def api_update_install():
    data = request.get_json(silent=True) or {}
    download_url = str(data.get("download_url") or "").strip() or None
    target_version = str(data.get("target_version") or "").strip() or None
    res = updater.iniciar_atualizacao(download_url=download_url, target_version=target_version)
    status_code = 200 if res.get("ok") else 400
    return jsonify(res), status_code


@app.route("/api/update/status")
def api_update_status():
    return jsonify({"ok": True, **updater.obter_status_atualizacao()})


@app.route("/api/notas")
def api_notas():
    tipo = request.args.get("tipo", "FORNECEDOR").upper()
    filial = request.args.get("filial", "").strip() or None
    operacao = request.args.get("operacao", "").strip() or None
    dias = int(request.args.get("dias", "60") or 60)
    dt_ini = request.args.get("inicio", "").strip() or None
    dt_fim = request.args.get("fim", "").strip() or None
    termo = request.args.get("q", "").strip() or None
    try:
        if tipo == "CLIENTE":
            rows, err = database.buscar_notas_clientes(
                filial=filial, dias=dias, data_inicio=dt_ini, data_fim=dt_fim, termo_busca=termo
            )
        else:
            rows, err = database.buscar_notas_compras(
                filial=filial, operacao=operacao, dias=dias, data_inicio=dt_ini, data_fim=dt_fim, termo_busca=termo
            )
        if err:
            return jsonify({"ok": False, "error": str(err)}), 500
        return jsonify({"ok": True, "notas": [_ser_row(r) for r in (rows or [])]})
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/danfe/pdf")
def api_danfe_pdf():
    chave = request.args.get("chave_interna", "").strip()
    tipo = request.args.get("tipo", "FORNECEDOR").upper()
    dl = request.args.get("download", "0") == "1"
    if not chave:
        return jsonify({"ok": False, "error": "Chave interna não informada."}), 400
    tmp = os.path.join(tempfile.gettempdir(), f"danfe_{os.getpid()}.pdf")
    try:
        gerador_danfe.gerar_danfe_pdf(chave, tipo_movimento=tipo, caminho_saida=tmp)
        with open(tmp, "rb") as f:
            buf = io.BytesIO(f.read())
        ts = datetime.now().strftime("%d-%m-%Y_%H%M%S")
        return send_file(
            buf,
            mimetype="application/pdf",
            as_attachment=dl,
            download_name=f"DANFE_{chave}_{ts}.pdf",
        )
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


@app.route("/api/excel", methods=["POST"])
def api_excel():
    data = request.get_json(force=True) or {}
    notas = data.get("notas") or []
    tipo = data.get("tipo", "FORNECEDOR")
    if not notas:
        return jsonify({"ok": False, "error": "Nenhuma nota para exportar."}), 400
    tmp = os.path.join(tempfile.gettempdir(), f"notas_{os.getpid()}.xlsx")
    try:
        danfe_service.exportar_para_excel(notas, tmp, aba_nome=f"Notas {tipo}")
        with open(tmp, "rb") as f:
            buf = io.BytesIO(f.read())
        return send_file(
            buf,
            mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            as_attachment=True,
            download_name=f"Notas_{tipo}.xlsx",
        )
    except Exception as e:
        return jsonify({"ok": False, "error": str(e)}), 500


def _abrir_como_programa(url: str):
    profile_dir = os.path.join(tempfile.gettempdir(), "ln_app_notas")
    candidatos = [
        shutil.which("msedge"),
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        shutil.which("chrome"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    ]
    for exe in candidatos:
        if exe and os.path.exists(exe):
            subprocess.Popen([
                exe,
                f"--app={url}",
                f"--user-data-dir={profile_dir}",
                "--new-window",
                "--start-maximized",
            ])
            return
    webbrowser.open(url)


def _esperar_porta(port: int):
    for _ in range(50):
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=0.3):
                return True
        except OSError:
            time.sleep(0.1)
    return False


def _abrir_janela_nativa(url: str):
    try:
        import webview
        webview.create_window("Lojas Nordestina — Notas & DANFE", url, maximized=True)
        webview.start()
        return True
    except Exception:
        return False


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--no-login", action="store_true")
    parser.add_argument("--no-browser", action="store_true")
    parser.add_argument("--port", type=int, default=5066)
    args = parser.parse_args()

    if not args.no_login:
        try:
            from auth_icompany import solicitar_login_icompany
            ico = os.path.join(BASE_DIR, "static", "img", "danfe.ico")
            logo = os.path.join(BASE_DIR, "static", "img", "logo-nord.png")
            user = solicitar_login_icompany(
                titulo_app="Lojas Nordestina — Notas & DANFE",
                arquivo_icone=ico if os.path.exists(ico) else None,
                arquivo_logo=logo if os.path.exists(logo) else None,
                niveis_bloqueados={"03", "05", "07", "09", "55", "90", "93", "94", "95", "96", "97", "99"},
            )
            if not user:
                sys.exit(0)
            USUARIO_LOGADO = user
        except Exception as exc:
            print(f"Aviso login: {exc}")

    def _run_server():
        app.run(host="127.0.0.1", port=args.port, debug=False, use_reloader=False)

    if args.no_browser:
        _run_server()
    else:
        threading.Thread(target=_run_server, daemon=True).start()
        _esperar_porta(args.port)
        url = f"http://127.0.0.1:{args.port}/"
        if not _abrir_janela_nativa(url):
            _abrir_como_programa(url)
        os._exit(0)

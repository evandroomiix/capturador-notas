"""
Aplicativo Desktop - Capturador de Notas Fiscais e Emissor de DANFE (SEFAZ)
Lojas Nordestina - iCompany ERP
Desenvolvido por Evandro Magno

Funcionalidades:
- Autenticação oficial com usuário e senha do iCompany ERP
- Aba de Fornecedores (Compras - Operações 01 e 50)
- Aba de Clientes (Vendas / Saídas)
- Filtro por Filiais, Operações, Períodos Pré-definidos (até 2+ anos) e Intervalo de Datas Início/Fim Personalizado
- Visualização e Download direto de DANFE em PDF no padrão oficial SEFAZ (sem sites externos)
- Cópia da Chave de Acesso de 44 dígitos
- Exportação para planilha Excel (.xlsx)
"""

import os
import sys
import threading
from datetime import datetime, date, timedelta
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
import customtkinter as ctk
from PIL import Image

import config
import database
import danfe_service

# Configuração de Aparência CustomTkinter
ctk.set_appearance_mode("Light")
ctk.set_default_color_theme("green")

class AppCapturadorNotas(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("iCompany ERP - Emissão de DANFE (Fornecedores & Clientes)")
        self.geometry("1300x840")
        self.minsize(1050, 680)

        # Ícone da Janela
        self.configurar_icone()

        # Estado da Sessão
        self.usuario_logado = None
        self.aba_ativa = "FORNECEDOR" # "FORNECEDOR" ou "CLIENTE"
        self.notas_fornecedor = []
        self.notas_cliente = []
        self.nota_selecionada = None

        # Container Principal
        self.container_principal = ctk.CTkFrame(self, fg_color=("#F8FAFC", "#07110D"))
        self.container_principal.pack(fill="both", expand=True)

        # Inicia pela Tela de Login Oficial
        self.construir_tela_login()

    def configurar_icone(self):
        try:
            caminho_ico = os.path.join(os.path.dirname(__file__), "assets", "logo_nordestina.ico")
            if os.path.exists(caminho_ico):
                self.iconbitmap(caminho_ico)
        except Exception:
            pass

    # =============================================================
    # TELA DE LOGIN (OFICIAL ICOMPANY)
    # =============================================================
    def construir_tela_login(self):
        for widget in self.container_principal.winfo_children():
            widget.destroy()

        frame_centro = ctk.CTkFrame(self.container_principal, fg_color="transparent")
        frame_centro.place(relx=0.5, rely=0.5, anchor="center")

        # Card de Login Moderno (Branco com borda sutil)
        card = ctk.CTkFrame(
            frame_centro, 
            fg_color="#FFFFFF", 
            corner_radius=16, 
            width=440, 
            height=540,
            border_width=1,
            border_color="#E2E8F0"
        )
        card.pack(padx=20, pady=20)
        card.pack_propagate(False)

        # Cabeçalho do Card (Verde Escuro Lojas Nordestina)
        f_top = ctk.CTkFrame(card, fg_color="#14532D", height=100, corner_radius=14)
        f_top.pack(fill="x", padx=4, pady=4)
        f_top.pack_propagate(False)

        lbl_logo = ctk.CTkLabel(
            f_top, 
            text="LOJAS NORDESTINA", 
            font=ctk.CTkFont(size=20, weight="bold"),
            text_color="#FFFFFF"
        )
        lbl_logo.pack(pady=(22, 2))

        lbl_sub = ctk.CTkLabel(
            f_top, 
            text="iCompany ERP - Emissor de DANFE", 
            font=ctk.CTkFont(size=12),
            text_color="#86EFAC"
        )
        lbl_sub.pack()

        # Formulário
        f_form = ctk.CTkFrame(card, fg_color="transparent")
        f_form.pack(fill="both", expand=True, padx=35, pady=25)

        lbl_boas_vindas = ctk.CTkLabel(
            f_form, 
            text="Acesso ao Sistema", 
            font=ctk.CTkFont(size=18, weight="bold"),
            text_color="#0F172A"
        )
        lbl_boas_vindas.pack(anchor="w", pady=(0, 4))

        lbl_instrucao = ctk.CTkLabel(
            f_form, 
            text="Entre com seu usuário e senha do iCompany", 
            font=ctk.CTkFont(size=12),
            text_color="#64748B"
        )
        lbl_instrucao.pack(anchor="w", pady=(0, 20))

        # Campo Usuário
        lbl_u = ctk.CTkLabel(f_form, text="Usuário iCompany:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#334155")
        lbl_u.pack(anchor="w", pady=(0, 4))
        self.entry_login_user = ctk.CTkEntry(
            f_form, 
            placeholder_text="Digite seu usuário...", 
            height=42, 
            font=ctk.CTkFont(size=13),
            corner_radius=8,
            border_color="#CBD5E1"
        )
        self.entry_login_user.pack(fill="x", pady=(0, 16))
        self.entry_login_user.bind("<Return>", lambda e: self.entry_login_pass.focus())

        # Campo Senha
        lbl_s = ctk.CTkLabel(f_form, text="Senha:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#334155")
        lbl_s.pack(anchor="w", pady=(0, 4))
        self.entry_login_pass = ctk.CTkEntry(
            f_form, 
            placeholder_text="Digite sua senha...", 
            show="*", 
            height=42, 
            font=ctk.CTkFont(size=13),
            corner_radius=8,
            border_color="#CBD5E1"
        )
        self.entry_login_pass.pack(fill="x", pady=(0, 20))
        self.entry_login_pass.bind("<Return>", lambda e: self.executar_login())

        # Botão Entrar
        self.btn_entrar = ctk.CTkButton(
            f_form, 
            text="ENTRAR NO SISTEMA", 
            height=44, 
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color="#15803D", 
            hover_color="#166534",
            corner_radius=8,
            command=self.executar_login
        )
        self.btn_entrar.pack(fill="x", pady=(5, 12))

        # Mensagem de Status de Login
        self.lbl_login_status = ctk.CTkLabel(
            f_form, 
            text="", 
            font=ctk.CTkFont(size=12, weight="bold"),
            text_color="#DC2626"
        )
        self.lbl_login_status.pack()

        # Rodapé do Login
        lbl_dev = ctk.CTkLabel(
            self.container_principal, 
            text="Desenvolvido por Evandro Magno | Lojas Nordestina", 
            font=ctk.CTkFont(size=11),
            text_color="#94A3B8"
        )
        lbl_dev.pack(side="bottom", pady=15)

        self.entry_login_user.focus()

    def executar_login(self):
        usuario = self.entry_login_user.get().strip()
        senha = self.entry_login_pass.get()

        if not usuario:
            self.lbl_login_status.configure(text="Por favor, informe seu usuário.", text_color="#DC2626")
            self.entry_login_user.focus()
            return

        self.lbl_login_status.configure(text="Autenticando no iCompany...", text_color="#15803D")
        self.btn_entrar.configure(state="disabled")

        def autenticar():
            user_info, erro = database.autenticar_usuario(usuario, senha)
            self.after(0, lambda: self.finalizar_login(user_info, erro))

        threading.Thread(target=autenticar, daemon=True).start()

    def finalizar_login(self, user_info, erro):
        self.btn_entrar.configure(state="normal")
        if erro or not user_info:
            msg = erro if erro else "Usuário ou senha incorretos."
            self.lbl_login_status.configure(text=msg, text_color="#DC2626")
            self.entry_login_pass.delete(0, "end")
            self.entry_login_pass.focus()
            return

        self.usuario_logado = user_info
        self.construir_tela_principal()

    # =============================================================
    # TELA PRINCIPAL (SISTEMA COM ABAS E EMISSÃO DE DANFE)
    # =============================================================
    def construir_tela_principal(self):
        for widget in self.container_principal.winfo_children():
            widget.destroy()

        fil_padrao_cod = self.usuario_logado.get("filial_padrao", "00")
        nome_operador = self.usuario_logado.get("nome", "Operador")

        # 1. Barra Superior (Header Verde Oficial)
        header = ctk.CTkFrame(self.container_principal, height=62, fg_color=("#166534", "#0D1B15"), corner_radius=0)
        header.pack(fill="x")
        header.pack_propagate(False)

        f_titulos = ctk.CTkFrame(header, fg_color="transparent")
        f_titulos.pack(side="left", padx=20, pady=10)

        lbl_empresa = ctk.CTkLabel(
            f_titulos, 
            text="LOJAS NORDESTINA", 
            font=ctk.CTkFont(size=16, weight="bold"),
            text_color=("#FFFFFF", "#F0FDF4")
        )
        lbl_empresa.pack(anchor="w")

        lbl_desc = ctk.CTkLabel(
            f_titulos, 
            text="Capturador de Notas Fiscais e Emissor DANFE (Padrão SEFAZ)", 
            font=ctk.CTkFont(size=12),
            text_color=("#DCFCE7", "#94B8A8")
        )
        lbl_desc.pack(anchor="w")

        # Painel do Usuário
        f_user = ctk.CTkFrame(header, fg_color="transparent")
        f_user.pack(side="right", padx=20, pady=10)

        btn_sair = ctk.CTkButton(
            f_user, 
            text="Sair", 
            width=65, 
            height=32,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#15803D", "#13261E"), 
            hover_color=("#14532D", "#1F3A2E"),
            text_color=("#FFFFFF", "#F0FDF4"),
            corner_radius=6,
            command=self.construir_tela_login
        )
        btn_sair.pack(side="right", padx=(8, 0))

        self.btn_tema = ctk.CTkButton(
            f_user,
            text="Tema Escuro" if ctk.get_appearance_mode().lower() == "light" else "Tema Claro",
            width=98,
            height=32,
            font=ctk.CTkFont(size=11, weight="bold"),
            fg_color=("#14532D", "#13261E"),
            hover_color=("#15803D", "#1F3A2E"),
            text_color=("#FFFFFF", "#34D399"),
            corner_radius=6,
            command=self.alternar_tema,
        )
        self.btn_tema.pack(side="right", padx=(10, 0))

        lbl_user_badge = ctk.CTkLabel(
            f_user, 
            text=f"{nome_operador} (Filial {fil_padrao_cod})", 
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color=("#DCFCE7", "#34D399")
        )
        lbl_user_badge.pack(side="right")

        # 2. Painel Central de Conteúdo
        frame_corpo = ctk.CTkFrame(self.container_principal, fg_color="transparent")
        frame_corpo.pack(fill="both", expand=True, padx=20, pady=10)

        # ---------------------------------------------------------
        # BARRA DE ABAS PERSONALIZADA
        # ---------------------------------------------------------
        f_tab_bar = ctk.CTkFrame(frame_corpo, fg_color=("#E2E8F0", "#13261E"), corner_radius=10, height=44)
        f_tab_bar.pack(fill="x", pady=(0, 10))
        f_tab_bar.pack_propagate(False)

        self.btn_tab_fornec = ctk.CTkButton(
            f_tab_bar,
            text="Notas de Fornecedores (Compras - Op. 01 e 50)",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            corner_radius=8,
            command=lambda: self.selecionar_aba("FORNECEDOR")
        )
        self.btn_tab_fornec.pack(side="left", padx=4, pady=4, expand=True, fill="both")

        self.btn_tab_client = ctk.CTkButton(
            f_tab_bar,
            text="Notas de Clientes (Vendas)",
            font=ctk.CTkFont(size=13, weight="bold"),
            height=36,
            corner_radius=8,
            command=lambda: self.selecionar_aba("CLIENTE")
        )
        self.btn_tab_client.pack(side="left", padx=4, pady=4, expand=True, fill="both")

        # Container dos Conteúdos das Abas
        self.container_abas = ctk.CTkFrame(frame_corpo, fg_color=("#FFFFFF", "#0D1B15"), corner_radius=12, border_width=1, border_color=("#E2E8F0", "#1F3A2E"))
        self.container_abas.pack(fill="both", expand=True)

        self.frame_aba_fornec = ctk.CTkFrame(self.container_abas, fg_color=("#FFFFFF", "#0D1B15"))
        self.frame_aba_client = ctk.CTkFrame(self.container_abas, fg_color=("#FFFFFF", "#0D1B15"))

        # Configurar Estilo das Tabelas TTK
        self.configurar_estilo_tabelas()

        # Construir Conteúdos
        self.construir_conteudo_fornecedores(fil_padrao_cod)
        self.construir_conteudo_clientes(fil_padrao_cod)

        # 3. Painel de Ações Inferior (Visualizar / Baixar / Copiar / Exportar)
        self.construir_painel_acoes_inferior()

        # 4. Rodapé da Aplicação
        frame_rodape = ctk.CTkFrame(self.container_principal, height=28, fg_color="transparent")
        frame_rodape.pack(fill="x", padx=25, pady=(0, 6))

        self.lbl_rodape_status = ctk.CTkLabel(
            frame_rodape, 
            text="Carregando notas fiscais...", 
            font=ctk.CTkFont(size=12),
            text_color="#475569"
        )
        self.lbl_rodape_status.pack(side="left")

        lbl_assinatura = ctk.CTkLabel(
            frame_rodape, 
            text="Desenvolvido por Evandro Magno | Lojas Nordestina", 
            font=ctk.CTkFont(size=11, weight="bold"),
            text_color="#15803D"
        )
        lbl_assinatura.pack(side="right")

        # Seleciona Aba Inicial
        self.selecionar_aba("FORNECEDOR")
        self.after(250, self.executar_busca_fornecedores)

    def selecionar_aba(self, tipo):
        self.aba_ativa = tipo
        if tipo == "FORNECEDOR":
            self.btn_tab_fornec.configure(fg_color=("#166534", "#34D399"), text_color=("#FFFFFF", "#052E16"), hover_color=("#15803D", "#10B981"))
            self.btn_tab_client.configure(fg_color=("#E2E8F0", "#13261E"), text_color=("#0F172A", "#94B8A8"), hover_color=("#CBD5E1", "#1F3A2E"))
            self.frame_aba_client.pack_forget()
            self.frame_aba_fornec.pack(fill="both", expand=True, padx=10, pady=10)
            self.on_selecionar_nota_fornec(None)
            if not self.notas_fornecedor:
                self.executar_busca_fornecedores()
        else:
            self.btn_tab_client.configure(fg_color=("#166534", "#34D399"), text_color=("#FFFFFF", "#052E16"), hover_color=("#15803D", "#10B981"))
            self.btn_tab_fornec.configure(fg_color=("#E2E8F0", "#13261E"), text_color=("#0F172A", "#94B8A8"), hover_color=("#CBD5E1", "#1F3A2E"))
            self.frame_aba_fornec.pack_forget()
            self.frame_aba_client.pack(fill="both", expand=True, padx=10, pady=10)
            self.on_selecionar_nota_client(None)
            if not self.notas_cliente:
                self.executar_busca_clientes()

    def alternar_tema(self):
        atual = ctk.get_appearance_mode().lower()
        novo = "Dark" if atual == "light" else "Light"
        ctk.set_appearance_mode(novo)
        self.configurar_estilo_tabelas()
        if hasattr(self, "btn_tema"):
            self.btn_tema.configure(text="Tema Claro" if novo == "Dark" else "Tema Escuro")

    def configurar_estilo_tabelas(self):
        is_dark = ctk.get_appearance_mode().lower() == "dark"
        bg = "#0D1B15" if is_dark else "#FFFFFF"
        fg = "#F0FDF4" if is_dark else "#0F172A"
        hd_bg = "#13261E" if is_dark else "#DCFCE7"
        hd_fg = "#34D399" if is_dark else "#166534"
        sel_bg = "#1F3A2E" if is_dark else "#BBF7D0"
        sel_fg = "#34D399" if is_dark else "#14532D"

        style = ttk.Style()
        style.theme_use("clam")
        style.configure("DANFE.Treeview",
            background=bg,
            foreground=fg,
            rowheight=30,
            fieldbackground=bg,
            font=("Segoe UI", 10),
            borderwidth=0,
        )
        style.configure("DANFE.Treeview.Heading",
            background=hd_bg,
            foreground=hd_fg,
            font=("Segoe UI", 10, "bold"),
            relief="flat"
        )
        style.map("DANFE.Treeview",
            background=[("selected", sel_bg)],
            foreground=[("selected", sel_fg)]
        )

    # -------------------------------------------------------------
    # CONTEÚDO DA ABA DE FORNECEDORES (COMPRAS)
    # -------------------------------------------------------------
    def construir_conteudo_fornecedores(self, fil_padrao_cod):
        # Filtros
        f_filtro = ctk.CTkFrame(self.frame_aba_fornec, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color="#E2E8F0")
        f_filtro.pack(fill="x", padx=5, pady=(0, 8))

        # Linha 1 de Filtros: Filial, Operação, Período Preset, Intervalo Datas
        linha1 = ctk.CTkFrame(f_filtro, fg_color="transparent")
        linha1.pack(fill="x", padx=10, pady=(8, 4))

        # Filial
        lbl_f = ctk.CTkLabel(linha1, text="Filial:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_f.pack(side="left", padx=(0, 5))

        opcoes_filiais = ["TODAS AS FILIAIS"] + [f"{cod} - {info['nome']}" for cod, info in config.FILIAIS.items()]
        filial_inicial = "TODAS AS FILIAIS"
        for opc in opcoes_filiais:
            if opc.startswith(f"{fil_padrao_cod} -"):
                filial_inicial = opc
                break

        self.combo_filial_fornec = ctk.CTkComboBox(
            linha1, values=opcoes_filiais, width=190, height=34,
            font=ctk.CTkFont(size=12), dropdown_font=ctk.CTkFont(size=12),
            command=lambda v: self.executar_busca_fornecedores()
        )
        self.combo_filial_fornec.set(filial_inicial)
        self.combo_filial_fornec.pack(side="left", padx=(0, 15))

        # Operação
        lbl_op = ctk.CTkLabel(linha1, text="Operação:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_op.pack(side="left", padx=(0, 5))

        self.combo_op_fornec = ctk.CTkComboBox(
            linha1, 
            values=["Todas (01 e 50)", "01 - Compra Comercialização", "50 - Bonificação / Outras"], 
            width=180, height=34,
            font=ctk.CTkFont(size=12),
            command=lambda v: self.executar_busca_fornecedores()
        )
        self.combo_op_fornec.set("Todas (01 e 50)")
        self.combo_op_fornec.pack(side="left", padx=(0, 15))

        # Período Preset
        lbl_p = ctk.CTkLabel(linha1, text="Período:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_p.pack(side="left", padx=(0, 5))

        valores_periodo = [
            "Últimos 30 dias", 
            "Últimos 60 dias", 
            "Últimos 90 dias", 
            "Últimos 180 dias (6 meses)", 
            "Último 1 ano (365 dias)", 
            "Últimos 2 anos (730 dias)", 
            "Todas as Datas",
            "Personalizado"
        ]
        self.combo_per_fornec = ctk.CTkComboBox(
            linha1, 
            values=valores_periodo, 
            width=190, height=34,
            font=ctk.CTkFont(size=12),
            command=self.ao_mudar_preset_fornec
        )
        self.combo_per_fornec.set("Últimos 60 dias")
        self.combo_per_fornec.pack(side="left", padx=(0, 15))

        # Datas Início e Fim
        lbl_dini = ctk.CTkLabel(linha1, text="Início:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_dini.pack(side="left", padx=(0, 4))
        self.entry_dt_ini_fornec = ctk.CTkEntry(linha1, width=95, height=34, font=ctk.CTkFont(size=12), placeholder_text="DD/MM/AAAA")
        self.entry_dt_ini_fornec.pack(side="left", padx=(0, 10))
        self.entry_dt_ini_fornec.bind("<Return>", lambda e: self.executar_busca_fornecedores())

        lbl_dfim = ctk.CTkLabel(linha1, text="Fim:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_dfim.pack(side="left", padx=(0, 4))
        self.entry_dt_fim_fornec = ctk.CTkEntry(linha1, width=95, height=34, font=ctk.CTkFont(size=12), placeholder_text="DD/MM/AAAA")
        self.entry_dt_fim_fornec.pack(side="left", padx=(0, 15))
        self.entry_dt_fim_fornec.bind("<Return>", lambda e: self.executar_busca_fornecedores())

        # Inicializa as datas com o preset de 60 dias
        self.preencher_datas_por_preset("Últimos 60 dias", self.entry_dt_ini_fornec, self.entry_dt_fim_fornec)

        # Linha 2 de Filtros: Busca rápida e botão buscar
        linha2 = ctk.CTkFrame(f_filtro, fg_color="transparent")
        linha2.pack(fill="x", padx=10, pady=(2, 8))

        self.entry_busca_fornec = ctk.CTkEntry(
            linha2, 
            placeholder_text="🔍 Filtrar por Nº da Nota, Razão Social Fornecedor, CNPJ ou Chave...", 
            height=36, 
            font=ctk.CTkFont(size=12),
            corner_radius=8
        )
        self.entry_busca_fornec.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_busca_fornec.bind("<Return>", lambda e: self.executar_busca_fornecedores())

        btn_buscar = ctk.CTkButton(
            linha2, text="🔍 Buscar Notas", width=120, height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#15803D", hover_color="#166534",
            command=self.executar_busca_fornecedores
        )
        btn_buscar.pack(side="left")

        # Tabela Treeview
        frame_tabela = ctk.CTkFrame(self.frame_aba_fornec, fg_color="#FFFFFF")
        frame_tabela.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        cols = ("filial", "operacao", "numero_nota", "serie", "emissao", "parceiro", "documento", "valor", "chave")
        self.tree_fornec = ttk.Treeview(frame_tabela, columns=cols, show="headings", style="DANFE.Treeview", selectmode="browse")

        self.tree_fornec.heading("filial", text="Filial")
        self.tree_fornec.heading("operacao", text="Op.")
        self.tree_fornec.heading("numero_nota", text="Nº Nota")
        self.tree_fornec.heading("serie", text="Série")
        self.tree_fornec.heading("emissao", text="Emissão")
        self.tree_fornec.heading("parceiro", text="Fornecedor")
        self.tree_fornec.heading("documento", text="CNPJ Fornecedor")
        self.tree_fornec.heading("valor", text="Valor Total")
        self.tree_fornec.heading("chave", text="Chave de Acesso (44 dígitos)")

        self.tree_fornec.column("filial", width=125, minwidth=100, anchor="w")
        self.tree_fornec.column("operacao", width=50, minwidth=45, anchor="center")
        self.tree_fornec.column("numero_nota", width=85, minwidth=70, anchor="center")
        self.tree_fornec.column("serie", width=50, minwidth=45, anchor="center")
        self.tree_fornec.column("emissao", width=90, minwidth=80, anchor="center")
        self.tree_fornec.column("parceiro", width=250, minwidth=180, anchor="w")
        self.tree_fornec.column("documento", width=145, minwidth=120, anchor="center")
        self.tree_fornec.column("valor", width=110, minwidth=90, anchor="e")
        self.tree_fornec.column("chave", width=340, minwidth=250, anchor="w")

        scroll_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree_fornec.yview)
        scroll_x = ttk.Scrollbar(frame_tabela, orient="horizontal", command=self.tree_fornec.xview)
        self.tree_fornec.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree_fornec.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        frame_tabela.grid_rowconfigure(0, weight=1)
        frame_tabela.grid_columnconfigure(0, weight=1)

        self.tree_fornec.bind("<<TreeviewSelect>>", self.on_selecionar_nota_fornec)
        self.tree_fornec.bind("<Double-1>", lambda e: self.acao_visualizar_danfe())

    def ao_mudar_preset_fornec(self, preset):
        self.preencher_datas_por_preset(preset, self.entry_dt_ini_fornec, self.entry_dt_fim_fornec)
        self.executar_busca_fornecedores()

    # -------------------------------------------------------------
    # CONTEÚDO DA ABA DE CLIENTES (VENDAS)
    # -------------------------------------------------------------
    def construir_conteudo_clientes(self, fil_padrao_cod):
        # Filtros
        f_filtro = ctk.CTkFrame(self.frame_aba_client, fg_color="#F8FAFC", corner_radius=10, border_width=1, border_color="#E2E8F0")
        f_filtro.pack(fill="x", padx=5, pady=(0, 8))

        linha1 = ctk.CTkFrame(f_filtro, fg_color="transparent")
        linha1.pack(fill="x", padx=10, pady=(8, 4))

        # Filial
        lbl_f = ctk.CTkLabel(linha1, text="Filial:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_f.pack(side="left", padx=(0, 5))

        opcoes_filiais = ["TODAS AS FILIAIS"] + [f"{cod} - {info['nome']}" for cod, info in config.FILIAIS.items()]
        filial_inicial = "TODAS AS FILIAIS"
        for opc in opcoes_filiais:
            if opc.startswith(f"{fil_padrao_cod} -"):
                filial_inicial = opc
                break

        self.combo_filial_client = ctk.CTkComboBox(
            linha1, values=opcoes_filiais, width=200, height=34,
            font=ctk.CTkFont(size=12), dropdown_font=ctk.CTkFont(size=12),
            command=lambda v: self.executar_busca_clientes()
        )
        self.combo_filial_client.set(filial_inicial)
        self.combo_filial_client.pack(side="left", padx=(0, 15))

        # Período Preset
        lbl_p = ctk.CTkLabel(linha1, text="Período:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_p.pack(side="left", padx=(0, 5))

        valores_periodo = [
            "Últimos 15 dias",
            "Últimos 30 dias", 
            "Últimos 60 dias", 
            "Últimos 90 dias", 
            "Últimos 180 dias (6 meses)", 
            "Último 1 ano (365 dias)", 
            "Últimos 2 anos (730 dias)", 
            "Todas as Datas",
            "Personalizado"
        ]
        self.combo_per_client = ctk.CTkComboBox(
            linha1, 
            values=valores_periodo, 
            width=190, height=34,
            font=ctk.CTkFont(size=12),
            command=self.ao_mudar_preset_client
        )
        self.combo_per_client.set("Últimos 30 dias")
        self.combo_per_client.pack(side="left", padx=(0, 15))

        # Datas Início e Fim
        lbl_dini = ctk.CTkLabel(linha1, text="Início:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_dini.pack(side="left", padx=(0, 4))
        self.entry_dt_ini_client = ctk.CTkEntry(linha1, width=95, height=34, font=ctk.CTkFont(size=12), placeholder_text="DD/MM/AAAA")
        self.entry_dt_ini_client.pack(side="left", padx=(0, 10))
        self.entry_dt_ini_client.bind("<Return>", lambda e: self.executar_busca_clientes())

        lbl_dfim = ctk.CTkLabel(linha1, text="Fim:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1E293B")
        lbl_dfim.pack(side="left", padx=(0, 4))
        self.entry_dt_fim_client = ctk.CTkEntry(linha1, width=95, height=34, font=ctk.CTkFont(size=12), placeholder_text="DD/MM/AAAA")
        self.entry_dt_fim_client.pack(side="left", padx=(0, 15))
        self.entry_dt_fim_client.bind("<Return>", lambda e: self.executar_busca_clientes())

        # Inicializa as datas com o preset de 30 dias
        self.preencher_datas_por_preset("Últimos 30 dias", self.entry_dt_ini_client, self.entry_dt_fim_client)

        # Linha 2 de Filtros: Busca rápida e botão buscar
        linha2 = ctk.CTkFrame(f_filtro, fg_color="transparent")
        linha2.pack(fill="x", padx=10, pady=(2, 8))

        self.entry_busca_client = ctk.CTkEntry(
            linha2, 
            placeholder_text="🔍 Filtrar por Nº da Nota, Nome do Cliente, CPF ou Chave...", 
            height=36, 
            font=ctk.CTkFont(size=12),
            corner_radius=8
        )
        self.entry_busca_client.pack(side="left", fill="x", expand=True, padx=(0, 10))
        self.entry_busca_client.bind("<Return>", lambda e: self.executar_busca_clientes())

        btn_buscar = ctk.CTkButton(
            linha2, text="🔍 Buscar Notas", width=120, height=36,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color="#15803D", hover_color="#166534",
            command=self.executar_busca_clientes
        )
        btn_buscar.pack(side="left")

        # Tabela Treeview
        frame_tabela = ctk.CTkFrame(self.frame_aba_client, fg_color="#FFFFFF")
        frame_tabela.pack(fill="both", expand=True, padx=5, pady=(0, 5))

        cols = ("filial", "operacao", "numero_nota", "serie", "emissao", "parceiro", "documento", "valor", "chave")
        self.tree_client = ttk.Treeview(frame_tabela, columns=cols, show="headings", style="DANFE.Treeview", selectmode="browse")

        self.tree_client.heading("filial", text="Filial")
        self.tree_client.heading("operacao", text="Op.")
        self.tree_client.heading("numero_nota", text="Nº Nota")
        self.tree_client.heading("serie", text="Série")
        self.tree_client.heading("emissao", text="Emissão")
        self.tree_client.heading("parceiro", text="Cliente")
        self.tree_client.heading("documento", text="CPF / CNPJ")
        self.tree_client.heading("valor", text="Valor Total")
        self.tree_client.heading("chave", text="Chave de Acesso (44 dígitos)")

        self.tree_client.column("filial", width=125, minwidth=100, anchor="w")
        self.tree_client.column("operacao", width=50, minwidth=45, anchor="center")
        self.tree_client.column("numero_nota", width=85, minwidth=70, anchor="center")
        self.tree_client.column("serie", width=50, minwidth=45, anchor="center")
        self.tree_client.column("emissao", width=90, minwidth=80, anchor="center")
        self.tree_client.column("parceiro", width=250, minwidth=180, anchor="w")
        self.tree_client.column("documento", width=145, minwidth=120, anchor="center")
        self.tree_client.column("valor", width=110, minwidth=90, anchor="e")
        self.tree_client.column("chave", width=340, minwidth=250, anchor="w")

        scroll_y = ttk.Scrollbar(frame_tabela, orient="vertical", command=self.tree_client.yview)
        scroll_x = ttk.Scrollbar(frame_tabela, orient="horizontal", command=self.tree_client.xview)
        self.tree_client.configure(yscrollcommand=scroll_y.set, xscrollcommand=scroll_x.set)

        self.tree_client.grid(row=0, column=0, sticky="nsew")
        scroll_y.grid(row=0, column=1, sticky="ns")
        scroll_x.grid(row=1, column=0, sticky="ew")

        frame_tabela.grid_rowconfigure(0, weight=1)
        frame_tabela.grid_columnconfigure(0, weight=1)

        self.tree_client.bind("<<TreeviewSelect>>", self.on_selecionar_nota_client)
        self.tree_client.bind("<Double-1>", lambda e: self.acao_visualizar_danfe())

    def ao_mudar_preset_client(self, preset):
        self.preencher_datas_por_preset(preset, self.entry_dt_ini_client, self.entry_dt_fim_client)
        self.executar_busca_clientes()

    def preencher_datas_por_preset(self, preset, entry_ini, entry_fim):
        hoje = date.today()
        dias = 60
        if "15 dias" in preset: dias = 15
        elif "30 dias" in preset: dias = 30
        elif "60 dias" in preset: dias = 60
        elif "90 dias" in preset: dias = 90
        elif "180 dias" in preset: dias = 180
        elif "1 ano" in preset: dias = 365
        elif "2 anos" in preset: dias = 730
        elif "Todas" in preset:
            entry_ini.delete(0, "end")
            entry_ini.insert(0, "01/01/2020")
            entry_fim.delete(0, "end")
            entry_fim.insert(0, hoje.strftime("%d/%m/%Y"))
            return
        elif "Personalizado" in preset:
            return

        dt_ini = hoje - timedelta(days=dias)
        entry_ini.delete(0, "end")
        entry_ini.insert(0, dt_ini.strftime("%d/%m/%Y"))
        entry_fim.delete(0, "end")
        entry_fim.insert(0, hoje.strftime("%d/%m/%Y"))

    # -------------------------------------------------------------
    # PAINEL DE AÇÕES INFERIOR
    # -------------------------------------------------------------
    def construir_painel_acoes_inferior(self):
        card_acoes = ctk.CTkFrame(
            self.container_principal, 
            fg_color="#FFFFFF", 
            border_width=1, 
            border_color="#DCFCE7",
            corner_radius=12
        )
        card_acoes.pack(fill="x", padx=20, pady=(0, 10))

        # Linha 1: Detalhes da Nota Selecionada
        f_det = ctk.CTkFrame(card_acoes, fg_color="transparent")
        f_det.pack(fill="x", padx=15, pady=(10, 6))

        self.lbl_detalhes_nota = ctk.CTkLabel(
            f_det, 
            text="Nenhuma nota fiscal selecionada. Clique em uma linha da tabela acima.", 
            font=ctk.CTkFont(size=13, weight="bold"),
            text_color="#1E293B"
        )
        self.lbl_detalhes_nota.pack(side="left")

        self.entry_chave_display = ctk.CTkEntry(
            f_det, width=440, height=34,
            font=ctk.CTkFont(family="Consolas", size=12, weight="bold"),
            text_color="#14532D",
            fg_color="#F0FDF4",
            border_color="#86EFAC",
            corner_radius=6
        )
        self.entry_chave_display.pack(side="right", padx=(10, 0))
        self.entry_chave_display.insert(0, "")
        self.entry_chave_display.configure(state="readonly")

        lbl_ch = ctk.CTkLabel(f_det, text="Chave NF-e:", font=ctk.CTkFont(size=12, weight="bold"), text_color="#15803D")
        lbl_ch.pack(side="right")

        # Linha 2: Botões de Ação Direta
        f_botoes = ctk.CTkFrame(card_acoes, fg_color="transparent")
        f_botoes.pack(fill="x", padx=15, pady=(0, 12))

        # BOTÃO VISUALIZAR DANFE
        self.btn_visualizar = ctk.CTkButton(
            f_botoes, 
            text="VISUALIZAR DANFE", 
            height=44, 
            width=210,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#166534", "#34D399"), 
            hover_color=("#15803D", "#10B981"),
            text_color=("#FFFFFF", "#052E16"),
            state="disabled",
            command=self.acao_visualizar_danfe
        )
        self.btn_visualizar.pack(side="left", padx=(0, 12))

        # BOTÃO BAIXAR PDF
        self.btn_baixar = ctk.CTkButton(
            f_botoes, 
            text="BAIXAR PDF", 
            height=44, 
            width=180,
            font=ctk.CTkFont(size=13, weight="bold"),
            fg_color=("#14532D", "#13261E"), 
            hover_color=("#0F3A20", "#1F3A2E"),
            text_color=("#FFFFFF", "#F0FDF4"),
            state="disabled",
            command=self.acao_baixar_danfe
        )
        self.btn_baixar.pack(side="left", padx=(0, 12))

        # BOTÃO COPIAR CHAVE
        self.btn_copiar = ctk.CTkButton(
            f_botoes, 
            text="Copiar Chave", 
            height=44, 
            width=160,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#E2E8F0", "#13261E"),
            hover_color=("#CBD5E1", "#1F3A2E"),
            text_color=("#0F172A", "#F0FDF4"),
            state="disabled",
            command=self.acao_copiar_chave
        )
        self.btn_copiar.pack(side="left", padx=(0, 12))

        # BOTÃO EXPORTAR EXCEL
        self.btn_excel = ctk.CTkButton(
            f_botoes, 
            text="Exportar Planilha (.xlsx)", 
            height=44, 
            width=190,
            font=ctk.CTkFont(size=12, weight="bold"),
            fg_color=("#F1F5F9", "#13261E"),
            hover_color=("#E2E8F0", "#1F3A2E"),
            text_color=("#334155", "#94B8A8"),
            command=self.acao_exportar_excel
        )
        self.btn_excel.pack(side="right")

    # -------------------------------------------------------------
    # GESTÃO DE BUSCA NO BANCO DE DADOS
    # -------------------------------------------------------------
    def executar_busca_fornecedores(self):
        self.lbl_rodape_status.configure(text="🔍 Buscando compras emitidas com NF-e...")

        fil_sel = self.combo_filial_fornec.get()
        filial = None if fil_sel.startswith("TODAS") else fil_sel.split(" - ")[0].strip()

        op_sel = self.combo_op_fornec.get()
        operacao = "01" if op_sel.startswith("01") else ("50" if op_sel.startswith("50") else None)

        dt_ini = self.entry_dt_ini_fornec.get().strip()
        dt_fim = self.entry_dt_fim_fornec.get().strip()
        termo = self.entry_busca_fornec.get().strip()

        def tarefa():
            notas, erro = database.buscar_notas_compras(
                filial=filial, 
                operacao=operacao, 
                data_inicio=dt_ini if dt_ini else None, 
                data_fim=dt_fim if dt_fim else None, 
                termo_busca=termo
            )
            self.after(0, lambda: self.atualizar_tabela_fornec(notas, erro))

        threading.Thread(target=tarefa, daemon=True).start()

    def atualizar_tabela_fornec(self, notas, erro):
        for item in self.tree_fornec.get_children():
            self.tree_fornec.delete(item)

        if erro:
            self.lbl_rodape_status.configure(text=f"❌ {erro}", text_color="#DC2626")
            self.notas_fornecedor = []
            return

        self.notas_fornecedor = notas
        for i, n in enumerate(notas):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree_fornec.insert("", "end", iid=str(i), values=(
                n['filial_nome'],
                n['operacao_cod'],
                n['numero_nota'],
                n['serie'],
                n['data_emissao'],
                n['nome_parceiro'],
                n['documento_parceiro'],
                n['valor_total_fmt'],
                n['chave_nfe']
            ), tags=(tag,))

        self.tree_fornec.tag_configure("par", background="#FFFFFF")
        self.tree_fornec.tag_configure("impar", background="#F8FAFC")

        self.lbl_rodape_status.configure(
            text=f"Total: {len(notas)} nota(s) fiscal(is) de compras encontradas.",
            text_color="#14532D"
        )
        if notas:
            self.tree_fornec.selection_set("0")
            self.tree_fornec.focus("0")
            self.on_selecionar_nota_fornec(None)
        else:
            self.desabilitar_botoes()

    def executar_busca_clientes(self):
        self.lbl_rodape_status.configure(text="🔍 Buscando notas fiscais de clientes...")

        fil_sel = self.combo_filial_client.get()
        filial = None if fil_sel.startswith("TODAS") else fil_sel.split(" - ")[0].strip()

        dt_ini = self.entry_dt_ini_client.get().strip()
        dt_fim = self.entry_dt_fim_client.get().strip()
        termo = self.entry_busca_client.get().strip()

        def tarefa():
            notas, erro = database.buscar_notas_clientes(
                filial=filial, 
                data_inicio=dt_ini if dt_ini else None, 
                data_fim=dt_fim if dt_fim else None, 
                termo_busca=termo
            )
            self.after(0, lambda: self.atualizar_tabela_client(notas, erro))

        threading.Thread(target=tarefa, daemon=True).start()

    def atualizar_tabela_client(self, notas, erro):
        for item in self.tree_client.get_children():
            self.tree_client.delete(item)

        if erro:
            self.lbl_rodape_status.configure(text=f"❌ {erro}", text_color="#DC2626")
            self.notas_cliente = []
            return

        self.notas_cliente = notas
        for i, n in enumerate(notas):
            tag = "par" if i % 2 == 0 else "impar"
            self.tree_client.insert("", "end", iid=str(i), values=(
                n['filial_nome'],
                n['operacao_cod'],
                n['numero_nota'],
                n['serie'],
                n['data_emissao'],
                n['nome_parceiro'],
                n['documento_parceiro'],
                n['valor_total_fmt'],
                n['chave_nfe']
            ), tags=(tag,))

        self.tree_client.tag_configure("par", background="#FFFFFF")
        self.tree_client.tag_configure("impar", background="#F8FAFC")

        self.lbl_rodape_status.configure(
            text=f"Total: {len(notas)} nota(s) fiscal(is) de clientes encontradas.",
            text_color="#14532D"
        )
        if notas:
            self.tree_client.selection_set("0")
            self.tree_client.focus("0")
            self.on_selecionar_nota_client(None)
        else:
            self.desabilitar_botoes()

    # -------------------------------------------------------------
    # SELEÇÃO DE ITENS E ATIVAÇÃO DOS BOTÕES
    # -------------------------------------------------------------
    def on_selecionar_nota_fornec(self, event):
        sel = self.tree_fornec.selection()
        if not sel:
            self.desabilitar_botoes()
            return
        idx = int(sel[0])
        if idx < len(self.notas_fornecedor):
            self.nota_selecionada = self.notas_fornecedor[idx]
            self.habilitar_botoes(self.nota_selecionada)

    def on_selecionar_nota_client(self, event):
        sel = self.tree_client.selection()
        if not sel:
            self.desabilitar_botoes()
            return
        idx = int(sel[0])
        if idx < len(self.notas_cliente):
            self.nota_selecionada = self.notas_cliente[idx]
            self.habilitar_botoes(self.nota_selecionada)

    def habilitar_botoes(self, n):
        rotulo = "Fornecedor" if n['tipo_aba'] == 'FORNECEDOR' else "Cliente"
        txt_resumo = f"Nota: {n['numero_nota']} (Série {n['serie']}) | {rotulo}: {n['nome_parceiro']} | Valor: {n['valor_total_fmt']} | Emissão: {n['data_emissao']}"
        self.lbl_detalhes_nota.configure(text=txt_resumo)

        self.entry_chave_display.configure(state="normal")
        self.entry_chave_display.delete(0, "end")
        self.entry_chave_display.insert(0, n['chave_nfe'])
        self.entry_chave_display.configure(state="readonly")

        self.btn_visualizar.configure(state="normal")
        self.btn_baixar.configure(state="normal")
        self.btn_copiar.configure(state="normal")

    def desabilitar_botoes(self):
        self.nota_selecionada = None
        self.lbl_detalhes_nota.configure(
            text="Nenhuma nota fiscal selecionada. Clique em uma linha da tabela acima."
        )
        self.entry_chave_display.configure(state="normal")
        self.entry_chave_display.delete(0, "end")
        self.entry_chave_display.configure(state="readonly")

        self.btn_visualizar.configure(state="disabled")
        self.btn_baixar.configure(state="disabled")
        self.btn_copiar.configure(state="disabled")

    # -------------------------------------------------------------
    # AÇÕES DO USUÁRIO (VISUALIZAR, BAIXAR, COPIAR, EXPORTAR)
    # -------------------------------------------------------------
    def acao_visualizar_danfe(self):
        if not self.nota_selecionada:
            return

        chave_interna = self.nota_selecionada['chave_interna']
        tipo_mov = self.nota_selecionada['tipo_aba']
        num_nota = self.nota_selecionada['numero_nota']

        self.lbl_rodape_status.configure(text=f"Gerando DANFE em PDF da nota {num_nota}...")
        self.btn_visualizar.configure(state="disabled")

        def tarefa():
            ok, msg = danfe_service.visualizar_danfe_nativo(chave_interna, tipo_mov)
            self.after(0, lambda: self.finalizar_acao_visualizar(ok, msg, num_nota))

        threading.Thread(target=tarefa, daemon=True).start()

    def finalizar_acao_visualizar(self, ok, msg, num_nota):
        self.btn_visualizar.configure(state="normal")
        if ok:
            self.lbl_rodape_status.configure(text=f"✅ DANFE da nota {num_nota} aberto com sucesso no visualizador!", text_color="#14532D")
        else:
            messagebox.showerror("Erro ao Gerar DANFE", msg)
            self.lbl_rodape_status.configure(text=f"❌ {msg}", text_color="#DC2626")

    def acao_baixar_danfe(self):
        if not self.nota_selecionada:
            return

        chave_interna = self.nota_selecionada['chave_interna']
        tipo_mov = self.nota_selecionada['tipo_aba']
        num_nota = self.nota_selecionada['numero_nota']
        chave_44 = self.nota_selecionada['chave_nfe']

        nome_padrao = f"DANFE_{num_nota}_{chave_44[:18]}.pdf"
        caminho_salvar = filedialog.asksaveasfilename(
            title="Salvar DANFE em PDF",
            defaultextension=".pdf",
            initialfile=nome_padrao,
            filetypes=[("Documento PDF", "*.pdf")]
        )
        if not caminho_salvar:
            return

        self.lbl_rodape_status.configure(text=f"Salvando DANFE da nota {num_nota} em PDF...")
        self.btn_baixar.configure(state="disabled")

        def tarefa():
            ok, msg = danfe_service.salvar_danfe_nativo(chave_interna, tipo_mov, caminho_salvar)
            self.after(0, lambda: self.finalizar_acao_baixar(ok, msg, num_nota))

        threading.Thread(target=tarefa, daemon=True).start()

    def finalizar_acao_baixar(self, ok, msg, num_nota):
        self.btn_baixar.configure(state="normal")
        if ok:
            self.lbl_rodape_status.configure(text=f"✅ DANFE da nota {num_nota} salvo com sucesso!", text_color="#14532D")
            messagebox.showinfo("Sucesso", f"DANFE da nota {num_nota} salvo com sucesso!")
        else:
            messagebox.showerror("Erro ao Salvar", msg)
            self.lbl_rodape_status.configure(text=f"❌ {msg}", text_color="#DC2626")

    def acao_copiar_chave(self):
        if not self.nota_selecionada:
            return
        chave = self.nota_selecionada['chave_nfe']
        if danfe_service.copiar_para_clipboard(chave):
            self.lbl_rodape_status.configure(text=f"📋 Chave de acesso copiada para a Área de Transferência!", text_color="#14532D")
            messagebox.showinfo("Chave Copiada", f"Chave copiada com sucesso:\n\n{chave}")
        else:
            messagebox.showwarning("Aviso", "Não foi possível copiar para a área de transferência.")

    def acao_exportar_excel(self):
        lista = self.notas_fornecedor if self.aba_ativa == "FORNECEDOR" else self.notas_cliente
        rotulo = "Fornecedores" if self.aba_ativa == "FORNECEDOR" else "Clientes"

        if not lista:
            messagebox.showwarning("Aviso", "Nenhuma nota na tabela para exportar.")
            return

        nome_padrao = f"Notas_Fiscais_{rotulo}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        caminho_salvar = filedialog.asksaveasfilename(
            title=f"Exportar Notas ({rotulo}) para Excel",
            defaultextension=".xlsx",
            initialfile=nome_padrao,
            filetypes=[("Planilha Excel", "*.xlsx")]
        )
        if not caminho_salvar:
            return

        self.lbl_rodape_status.configure(text="Gerando planilha Excel...")

        def tarefa():
            ok, msg = danfe_service.exportar_para_excel(lista, caminho_salvar, aba_nome=rotulo)
            self.after(0, lambda: self.finalizar_acao_excel(ok, msg))

        threading.Thread(target=tarefa, daemon=True).start()

    def finalizar_acao_excel(self, ok, msg):
        if ok:
            self.lbl_rodape_status.configure(text="✅ Planilha Excel exportada com sucesso!", text_color="#14532D")
            messagebox.showinfo("Exportação Concluída", msg)
        else:
            messagebox.showerror("Erro ao Exportar", msg)

if __name__ == "__main__":
    app = AppCapturadorNotas()
    app.mainloop()

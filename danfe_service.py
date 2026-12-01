"""
Serviço de Geração de DANFE Nativo, Visualização e Exportação
Lojas Nordestina - iCompany ERP
Desenvolvido por Evandro Magno
"""

import os
import shutil
import subprocess
import ctypes
from ctypes import wintypes
from datetime import datetime
import pandas as pd

import gerador_danfe

# Win32 Clipboard seguro
user32 = ctypes.windll.user32
kernel32 = ctypes.windll.kernel32

user32.GetClipboardData.restype = wintypes.HANDLE
user32.GetClipboardData.argtypes = [wintypes.UINT]
kernel32.GlobalLock.restype = ctypes.c_void_p
kernel32.GlobalLock.argtypes = [wintypes.HANDLE]
kernel32.GlobalUnlock.argtypes = [wintypes.HANDLE]

CF_UNICODETEXT = 13

def copiar_para_clipboard(texto: str) -> bool:
    """Copia a chave ou texto para a Área de Transferência do Windows."""
    if not texto:
        return False
    if not user32.OpenClipboard(None):
        return False
    try:
        user32.EmptyClipboard()
        encoded = (texto + '\0').encode('utf-16le')
        h_mem = kernel32.GlobalAlloc(0x0002, len(encoded))
        if not h_mem:
            return False
        p_mem = kernel32.GlobalLock(h_mem)
        ctypes.memmove(p_mem, encoded, len(encoded))
        kernel32.GlobalUnlock(h_mem)
        user32.SetClipboardData(CF_UNICODETEXT, h_mem)
        return True
    except Exception as e:
        print("Erro copiando para clipboard:", e)
        return False
    finally:
        user32.CloseClipboard()

def visualizar_danfe_nativo(c_chave_interna: str, tipo_movimento: str = 'FORNECEDOR') -> tuple[bool, str]:
    """
    Gera o DANFE PDF nativamente e abre imediatamente no visualizador padrão do Windows.
    """
    try:
        ok, caminho_pdf = gerador_danfe.gerar_danfe_pdf(c_chave_interna, tipo_movimento)
        if not ok:
            return False, caminho_pdf

        # Abre o PDF no visualizador padrão do Windows
        os.startfile(caminho_pdf)
        return True, "DANFE gerado e aberto com sucesso!"
    except Exception as e:
        return False, f"Erro ao visualizar DANFE: {e}"

def salvar_danfe_nativo(c_chave_interna: str, tipo_movimento: str = 'FORNECEDOR', destino_arquivo: str = None) -> tuple[bool, str]:
    """
    Gera o DANFE PDF nativamente e salva no destino especificado pelo usuário.
    """
    try:
        ok, caminho_pdf_temp = gerador_danfe.gerar_danfe_pdf(c_chave_interna, tipo_movimento)
        if not ok:
            return False, caminho_pdf_temp

        if destino_arquivo:
            shutil.copy2(caminho_pdf_temp, destino_arquivo)
            return True, f"DANFE salvo com sucesso em:\n{destino_arquivo}"

        return True, caminho_pdf_temp
    except Exception as e:
        return False, f"Erro ao salvar DANFE: {e}"

def exportar_para_excel(lista_notas: list, caminho_arquivo: str, aba_nome: str = 'Notas Fiscais') -> tuple[bool, str]:
    """
    Exporta a relação de notas fiscais exibida na grade para planilha Excel.
    """
    if not lista_notas:
        return False, "Nenhuma nota fiscal para exportar."

    try:
        dados = []
        for n in lista_notas:
            dados.append({
                'Filial': n['filial_nome'],
                'Operação': n['operacao_desc'],
                'Nº da Nota': n['numero_nota'],
                'Série': n['serie'],
                'Data Emissão': n['data_emissao'],
                'Data Entrada/Saída': n['data_entrada'],
                'Parceiro (Fornecedor/Cliente)': n['nome_parceiro'],
                'CNPJ/CPF': n['documento_parceiro'],
                'Valor Total': n['valor_total'],
                'Chave de Acesso (44 dígitos)': n['chave_nfe'],
                'Usuário ERP': n['usuario_lancamento']
            })

        df = pd.DataFrame(dados)

        with pd.ExcelWriter(caminho_arquivo, engine='openpyxl') as writer:
            df.to_excel(writer, index=False, sheet_name=aba_nome[:31])

        return True, f"Planilha exportada com sucesso:\n{caminho_arquivo}"
    except Exception as e:
        return False, f"Erro ao exportar para Excel: {e}"

"""
Camada de Acesso a Dados (PostgreSQL) - iCompany ERP
Autenticação de Usuários, Busca de Notas Fiscais (Fornecedores e Clientes)
Desenvolvido por Evandro Magno
"""

import hashlib
import psycopg2
from psycopg2 import pool
from psycopg2.extras import RealDictCursor
from contextlib import contextmanager
from datetime import datetime, date
from decimal import Decimal
from config import DB_CONFIG, FILIAIS, OPERACOES_COMPRA
import auth_icompany

_pool = None

def init_pool(minconn=1, maxconn=10):
    global _pool
    if _pool is None:
        _pool = psycopg2.pool.SimpleConnectionPool(
            minconn,
            maxconn,
            host=DB_CONFIG['host'],
            port=DB_CONFIG['port'],
            user=DB_CONFIG['user'],
            password=DB_CONFIG['password'],
            dbname=DB_CONFIG['database']
        )
    return _pool

@contextmanager
def get_db():
    global _pool
    if _pool is None:
        init_pool()
    conn = _pool.getconn()
    try:
        yield conn
    finally:
        _pool.putconn(conn)

def autenticar_usuario(usuario: str, senha_pura: str):
    """
    Autenticação Oficial iCompany (Módulo Universal dos Dashboards de Venda e Financeiro).
    """
    sucesso, res = auth_icompany.autenticar_credenciais_icompany(usuario, senha_pura)
    if not sucesso:
        return None, res

    filial_padrao = str(res.get("filial") or "00").strip().zfill(2)
    return {
        "usuario": res.get("usuario", usuario).strip(),
        "nome": res.get("nome", usuario).strip(),
        "nivel": res.get("nivel", "01"),
        "filial_padrao": filial_padrao if filial_padrao in FILIAIS else "00",
        "is_admin": res.get("nivel") == "99" or res.get("filial") == "TODAS"
    }, None

def normalizar_data(dt):
    """Normaliza formatos de data (str DD/MM/AAAA, str AAAA-MM-DD ou date/datetime) para AAAA-MM-DD."""
    if not dt:
        return None
    if isinstance(dt, (date, datetime)):
        return dt.strftime('%Y-%m-%d')
    s = str(dt).strip()
    if not s:
        return None
    if len(s) == 10 and s[2] == '/' and s[5] == '/':
        try:
            return datetime.strptime(s, '%d/%m/%Y').strftime('%Y-%m-%d')
        except ValueError:
            pass
    if len(s) == 10 and s[4] == '-' and s[7] == '-':
        return s
    return None

def buscar_notas_compras(filial=None, operacao=None, dias=60, data_inicio=None, data_fim=None, termo_busca=None, limit=1000):
    """
    Busca estritamente notas de compras que de fato possuem NF-e emitida (chave de 44 dígitos).
    Suporta filtro por intervalo de datas (início e fim) ou por período relativo em dias.
    """
    condicoes = [
        "m.c_op IN ('01', '50')",
        "m.c_cancel = false",
        "COALESCE(m.c_cancel2, false) = false",
        "COALESCE(m.sr_deleted, ' ') = ' '",
        "LENGTH(TRIM(m.c_chavenfe)) = 44" # Foca somente no que de fato foi emitido NF-e
    ]
    parametros = []

    if filial and filial != 'TODAS':
        condicoes.append("m.c_fil = %s")
        parametros.append(str(filial).strip().zfill(2))

    if operacao and operacao in ('01', '50'):
        condicoes.append("m.c_op = %s")
        parametros.append(operacao)

    dt_ini = normalizar_data(data_inicio)
    dt_fim = normalizar_data(data_fim)

    if dt_ini and dt_fim:
        condicoes.append("m.c_emissao >= %s AND m.c_emissao <= %s")
        parametros.extend([dt_ini, dt_fim])
    elif dt_ini:
        condicoes.append("m.c_emissao >= %s")
        parametros.append(dt_ini)
    elif dt_fim:
        condicoes.append("m.c_emissao <= %s")
        parametros.append(dt_fim)
    elif dias and int(dias) > 0:
        condicoes.append("m.c_emissao >= CURRENT_DATE - INTERVAL '%s days'")
        parametros.append(int(dias))

    if termo_busca:
        termo = f"%{termo_busca.strip()}%"
        condicoes.append("""(
            m.c_numero ILIKE %s OR 
            f.c_fornec ILIKE %s OR 
            f.c_fantasia ILIKE %s OR 
            f.c_cgccpf ILIKE %s OR 
            m.c_chavenfe ILIKE %s
        )""")
        parametros.extend([termo, termo, termo, termo, termo])

    where_clause = " AND ".join(condicoes)

    sql = f"""
        SELECT 
            m.c_fil AS filial,
            m.c_op AS operacao,
            TRIM(m.c_numero) AS numero_nota,
            TRIM(m.c_serie) AS serie,
            m.c_emissao AS data_emissao,
            m.c_data AS data_entrada,
            TRIM(m.c_codcf) AS cod_fornecedor,
            COALESCE(NULLIF(TRIM(f.c_fantasia), ''), NULLIF(TRIM(f.c_fornec), ''), 'FORNECEDOR NÃO ENCONTRADO') AS nome_fornecedor,
            COALESCE(TRIM(f.c_cgccpf), TRIM(f.c_cgc), '') AS cnpj_fornecedor,
            m.c_vlnota AS valor_total,
            TRIM(m.c_chavenfe) AS chave_nfe,
            TRIM(m.c_user) AS usuario_lancamento,
            m.c_chave AS chave_interna
        FROM a_movime m
        LEFT JOIN a_fornec f ON TRIM(f.c_codigo) = TRIM(SUBSTRING(m.c_codcf, 1, 8))
        WHERE {where_clause}
        ORDER BY m.c_emissao DESC, m.c_numero DESC
        LIMIT {int(limit)};
    """

    try:
        with get_db() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, parametros)
                rows = cur.fetchall()

                resultados = []
                for r in rows:
                    ch = r['chave_nfe'] or ''
                    fil_cod = r['filial']
                    fil_info = FILIAIS.get(fil_cod, {})
                    fil_nome = fil_info.get('nome', f"Filial {fil_cod}")

                    op_cod = r['operacao']
                    op_desc = OPERACOES_COMPRA.get(op_cod, f"Op {op_cod}")

                    vl = float(r['valor_total'] or 0.0)
                    dt_emissao_fmt = r['data_emissao'].strftime('%d/%m/%Y') if r['data_emissao'] else '-'
                    dt_entrada_fmt = r['data_entrada'].strftime('%d/%m/%Y') if r['data_entrada'] else '-'

                    cnpj_raw = r['cnpj_fornecedor'] or ''
                    if len(cnpj_raw) == 14 and cnpj_raw.isdigit():
                        cnpj_fmt = f"{cnpj_raw[:2]}.{cnpj_raw[2:5]}.{cnpj_raw[5:8]}/{cnpj_raw[8:12]}-{cnpj_raw[12:]}"
                    else:
                        cnpj_fmt = cnpj_raw

                    resultados.append({
                        'tipo_aba': 'FORNECEDOR',
                        'filial_cod': fil_cod,
                        'filial_nome': f"{fil_cod} - {fil_nome}",
                        'operacao_cod': op_cod,
                        'operacao_desc': op_desc,
                        'numero_nota': r['numero_nota'],
                        'serie': r['serie'] or '001',
                        'data_emissao': dt_emissao_fmt,
                        'data_entrada': dt_entrada_fmt,
                        'cod_parceiro': r['cod_fornecedor'],
                        'nome_parceiro': r['nome_fornecedor'],
                        'documento_parceiro': cnpj_fmt,
                        'valor_total': vl,
                        'valor_total_fmt': f"R$ {vl:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                        'chave_nfe': ch,
                        'tem_chave_valida': True,
                        'usuario_lancamento': r['usuario_lancamento'] or '-',
                        'chave_interna': r['chave_interna']
                    })

                return resultados, None
    except Exception as e:
        return [], f"Erro ao buscar compras de fornecedores: {e}"

def buscar_notas_clientes(filial=None, dias=60, data_inicio=None, data_fim=None, termo_busca=None, limit=1000):
    """
    Busca estritamente notas de vendas a clientes que de fato possuem NF-e emitida (chave de 44 dígitos).
    Suporta filtro por intervalo de datas (início e fim) ou por período relativo em dias.
    """
    condicoes = [
        "m.c_mov = '5'", # Vendas a Clientes / Saídas
        "m.c_cancel = false",
        "COALESCE(m.c_cancel2, false) = false",
        "COALESCE(m.sr_deleted, ' ') = ' '",
        "LENGTH(TRIM(m.c_chavenfe)) = 44" # Apenas notas com chave de acesso emitida
    ]
    parametros = []

    if filial and filial != 'TODAS':
        condicoes.append("m.c_fil = %s")
        parametros.append(str(filial).strip().zfill(2))

    dt_ini = normalizar_data(data_inicio)
    dt_fim = normalizar_data(data_fim)

    if dt_ini and dt_fim:
        condicoes.append("m.c_emissao >= %s AND m.c_emissao <= %s")
        parametros.extend([dt_ini, dt_fim])
    elif dt_ini:
        condicoes.append("m.c_emissao >= %s")
        parametros.append(dt_ini)
    elif dt_fim:
        condicoes.append("m.c_emissao <= %s")
        parametros.append(dt_fim)
    elif dias and int(dias) > 0:
        condicoes.append("m.c_emissao >= CURRENT_DATE - INTERVAL '%s days'")
        parametros.append(int(dias))

    if termo_busca:
        termo = f"%{termo_busca.strip()}%"
        condicoes.append("""(
            m.c_numero ILIKE %s OR 
            c.c_cliente ILIKE %s OR 
            c.c_fantasia ILIKE %s OR 
            c.c_cgccpf ILIKE %s OR 
            m.c_chavenfe ILIKE %s
        )""")
        parametros.extend([termo, termo, termo, termo, termo])

    where_clause = " AND ".join(condicoes)

    sql = f"""
        SELECT 
            m.c_fil AS filial,
            m.c_op AS operacao,
            TRIM(m.c_numero) AS numero_nota,
            TRIM(m.c_serie) AS serie,
            m.c_emissao AS data_emissao,
            m.c_data AS data_saida,
            TRIM(m.c_codcf) AS cod_cliente,
            COALESCE(NULLIF(TRIM(c.c_cliente), ''), NULLIF(TRIM(c.c_fantasia), ''), 'CONSUMIDOR') AS nome_cliente,
            COALESCE(TRIM(c.c_cgccpf), TRIM(c.c_cpf), '') AS cpf_cliente,
            m.c_vlnota AS valor_total,
            TRIM(m.c_chavenfe) AS chave_nfe,
            TRIM(m.c_user) AS usuario_lancamento,
            m.c_chave AS chave_interna
        FROM a_movime m
        LEFT JOIN a_client c ON TRIM(c.c_codigo) = TRIM(SUBSTRING(m.c_codcf, 1, 8))
        WHERE {where_clause}
        ORDER BY m.c_emissao DESC, m.c_numero DESC
        LIMIT {int(limit)};
    """

    try:
        with get_db() as conn:
            with conn.cursor(cursor_factory=RealDictCursor) as cur:
                cur.execute(sql, parametros)
                rows = cur.fetchall()

                resultados = []
                for r in rows:
                    ch = r['chave_nfe'] or ''
                    fil_cod = r['filial']
                    fil_info = FILIAIS.get(fil_cod, {})
                    fil_nome = fil_info.get('nome', f"Filial {fil_cod}")

                    op_cod = r['operacao']
                    op_desc = f"Op {op_cod} - Venda Cliente"

                    vl = float(r['valor_total'] or 0.0)
                    dt_emissao_fmt = r['data_emissao'].strftime('%d/%m/%Y') if r['data_emissao'] else '-'
                    dt_saida_fmt = r['data_saida'].strftime('%d/%m/%Y') if r['data_saida'] else '-'

                    cpf_raw = r['cpf_cliente'] or ''
                    if len(cpf_raw) == 11 and cpf_raw.isdigit():
                        cpf_fmt = f"{cpf_raw[:3]}.{cpf_raw[3:6]}.{cpf_raw[6:9]}-{cpf_raw[9:]}"
                    elif len(cpf_raw) == 14 and cpf_raw.isdigit():
                        cpf_fmt = f"{cpf_raw[:2]}.{cpf_raw[2:5]}.{cpf_raw[5:8]}/{cpf_raw[8:12]}-{cpf_raw[12:]}"
                    else:
                        cpf_fmt = cpf_raw

                    resultados.append({
                        'tipo_aba': 'CLIENTE',
                        'filial_cod': fil_cod,
                        'filial_nome': f"{fil_cod} - {fil_nome}",
                        'operacao_cod': op_cod,
                        'operacao_desc': op_desc,
                        'numero_nota': r['numero_nota'],
                        'serie': r['serie'] or '001',
                        'data_emissao': dt_emissao_fmt,
                        'data_entrada': dt_saida_fmt,
                        'cod_parceiro': r['cod_cliente'],
                        'nome_parceiro': r['nome_cliente'],
                        'documento_parceiro': cpf_fmt,
                        'valor_total': vl,
                        'valor_total_fmt': f"R$ {vl:,.2f}".replace(',', 'X').replace('.', ',').replace('X', '.'),
                        'chave_nfe': ch,
                        'tem_chave_valida': True,
                        'usuario_lancamento': r['usuario_lancamento'] or '-',
                        'chave_interna': r['chave_interna']
                    })

                return resultados, None
    except Exception as e:
        return [], f"Erro ao buscar notas de clientes: {e}"

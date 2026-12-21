"""
Configurações do Capturador de Notas de Compras e DANFE - iCompany ERP
Lojas Nordestina
"""

import os

# Versão oficial e repositório de releases (fonte única da verdade)
APP_VERSION = "2.2.0"
GITHUB_REPO = "evandroomiix/capturador-notas"
EXE_ASSET_NAME = "Capturador_Notas.exe"

DB_CONFIG = {
    'host': os.getenv('DB_HOST', '192.168.94.2'),
    'port': int(os.getenv('DB_PORT', 5432)),
    'user': os.getenv('DB_USER', 'icomp'),
    'password': os.getenv('DB_PASSWORD', 'icompdbpw'),
    'database': os.getenv('DB_NAME', 'ln')
}

# Mapeamento oficial de filiais da Nordestina
FILIAIS = {
    '00': {'nome': 'Viana (Matriz)', 'fantasia': 'LOJAS NORDESTINA - VIANA/CENTRO', 'cidade': 'VIANA'},
    '01': {'nome': 'Depósito Viana', 'fantasia': 'DEPOSITO - FAZENDA SAO JOAO', 'cidade': 'VIANA'},
    '02': {'nome': 'Licitação', 'fantasia': 'LOJAS NORDESTINA - LICITACAO', 'cidade': 'VIANA'},
    '03': {'nome': 'Penalva', 'fantasia': 'LOJAS NORDESTINA - PENALVA', 'cidade': 'PENALVA'},
    '04': {'nome': 'Barra do Sol', 'fantasia': 'LOJAS NORDESTINA - BARRA DO SOL', 'cidade': 'VIANA'},
    '05': {'nome': 'Vitória do Mearim', 'fantasia': 'LOJAS NORDESTINA - VITORIA DO MEARIM', 'cidade': 'VITORIA DO MEARIM'},
    '06': {'nome': 'Pedro do Rosário', 'fantasia': 'LOJAS NORDESTINA - PEDRO DO ROSARIO', 'cidade': 'PEDRO DO ROSARIO'},
    '07': {'nome': 'Matinha', 'fantasia': 'LOJAS NORDESTINA - MATINHA', 'cidade': 'MATINHA'},
    '08': {'nome': 'Olinda Nova', 'fantasia': 'LOJAS NORDESTINA - OLINDA NOVA', 'cidade': 'OLINDA NOVA DO MARANHAO'},
    '09': {'nome': 'Arari', 'fantasia': 'LOJAS NORDESTINA - ARARI', 'cidade': 'ARARI'},
    '10': {'nome': 'São Bento', 'fantasia': 'LOJAS NORDESTINA - SAO BENTO', 'cidade': 'SAO BENTO'},
    '11': {'nome': 'Monção', 'fantasia': 'LOJAS NORDESTINA - MONCAO', 'cidade': 'MONCAO'},
    '12': {'nome': 'Bequimão', 'fantasia': 'LOJAS NORDESTINA - BEQUIMAO', 'cidade': 'BEQUIMAO'},
    '96': {'nome': 'Jacaré', 'fantasia': 'LN PENALVA - JACARE', 'cidade': 'PENALVA'}
}

# Operações de Compras
OPERACOES_COMPRA = {
    '01': '01 - Compra p/ Comercialização',
    '50': '50 - Outras Compras / Bonificação'
}

# URLs dos Serviços de DANFE
URL_CONSULTA_DANFE = "https://consultadanfe.com/?chave={chave}"
URL_MEU_DANFE = "https://meudanfe.com.br/#"

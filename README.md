# iCompany ERP - Capturador de Notas Fiscais e Emissor de DANFE

**Desenvolvido por Evandro Magno | Lojas Nordestina**

Aplicativo nativo para Windows desenvolvido para pesquisar, visualizar e salvar o **DANFE oficial em PDF** (padrão SEFAZ) de qualquer nota fiscal de compra (fornecedores) ou venda (clientes), sem necessidade de sites de terceiros e sem necessidade de saber ou digitar a chave de 44 dígitos.

---

## 🚀 Principais Recursos

1. **Autenticação Oficial iCompany:**
   - Login com usuário e senha oficiais do banco de dados iCompany ERP (`a_usuari`).
   - Módulo criptográfico universal compatível com os Dashboards de Vendas e Financeiro (`MD5(UPPER(usuario) + senha)`).

2. **Abas com Alto Contraste (Branco e Verde):**
   - **📦 Notas de Fornecedores (Compras):** Foco estrito em notas com operações comerciais `01` (Compra Comercialização) e `50` (Bonificação/Outras).
   - **👥 Notas de Clientes (Vendas):** Movimentações de vendas a clientes (`c_mov = '5'`).
   - Aba ativa destacada em verde (`#15803D`) com texto branco; aba inativa em cinza suave com texto escuro de alta legibilidade (sem texto invisível).

3. **Filtro de Período Flexível (Histórico de 2+ Anos):**
   - **Predefinições Rápidas:** 15 dias, 30 dias, 60 dias, 90 dias, 180 dias (6 meses), 1 ano, 2 anos ou Todas as Datas.
   - **Intervalo Personalizado:** Campos de **Data Início** e **Data Fim** (`DD/MM/AAAA`) para buscar notas de qualquer data no passado (2, 3 ou mais anos).

4. **Gerador DANFE Nativo (Padrão Oficial SEFAZ):**
   - Construído em Python (ReportLab) com tipografia clássica SEFAZ (*Times-Roman / Times-Bold*).
   - Layout idêntico aos portais MeuDanfe e ConsultaDanfe:
     - Canhoto de recebimento destacado no topo.
     - Cabeçalho de 3 colunas (Emitente, DANFE, Código de Barras Code 128 e Chave de Acesso).
     - Natureza da operação e protocolo de autorização.
     - Destinatário / Remetente completo.
     - Fatura / Duplicatas parceladas.
     - Quadro de cálculo do imposto com 9 colunas e 2 linhas.
     - Transportador e volumes.
     - Tabela de produtos com grade vertical de 15 colunas que se estende por toda a página.
     - Dados adicionais e reservado ao fisco.
     - Rodapé com data/hora de impressão e autoria: *Desenvolvido por Evandro Magno*.

5. **Ações Rápidas na Grade:**
   - `👁️ VISUALIZAR DANFE`: Abre o PDF gerado diretamente no leitor de PDF padrão do Windows com 1 clique (ou duplo clique na linha).
   - `💾 BAIXAR PDF`: Permite escolher a pasta onde salvar o PDF da nota fiscal.
   - `📋 Copiar Chave`: Copia a chave de 44 dígitos diretamente para a Área de Transferência do Windows.
   - `📊 Exportar Planilha`: Exporta todas as notas filtradas na grade para arquivo `.xlsx` (Excel).

---

## 📁 Estrutura de Arquivos

- `app.py`: Interface gráfica em CustomTkinter com controle de abas, filtros e ações.
- `gerador_danfe.py`: Motor de geração do DANFE oficial em PDF.
- `database.py`: Camada de persistência PostgreSQL (`a_movime`, `a_lancam`, `a_filial`, `a_fornec`, `a_client`, `a_produt`).
- `auth_icompany.py`: Módulo universal de autenticação de credenciais iCompany.
- `danfe_service.py`: Serviços de clipboard, visualização nativa, download e exportação para Excel.
- `config.py`: Mapeamento das filiais e operações.
- `INICIAR_APP.bat`: Inicializador sem janela preta de terminal.

# Kilovera · Planejamento Estratégico

Aplicativo em Streamlit para elaborar e acompanhar o planejamento estratégico da Kilovera. Usa o mesmo design system do Kilovera ERP.

## Módulos

| Grupo | Tela | O que faz |
|---|---|---|
| Visão geral | **Painel Estratégico** | Saúde da estratégia, farol dos objetivos por perspectiva, indicadores críticos, OKRs, ações atrasadas e riscos críticos |
| Direcionamento | **Identidade Estratégica** | Missão, visão, valores, propósito, posicionamento, proposta de valor, público-alvo, diferenciais, horizonte do plano e pilares |
| | **Sócios & Áreas** | Composição societária (com gráfico) e áreas responsáveis |
| Diagnóstico | **SWOT & TOWS** | Matriz SWOT com impacto, postura estratégica sugerida e estratégias cruzadas (SO/ST/WO/WT) ligadas a objetivos |
| | **PESTEL** | Fatores macroambientais com efeito, relevância e tendência |
| Estratégia | **Mapa Estratégico (BSC)** | Objetivos nas 4 perspectivas do Balanced Scorecard, com farol consolidado a partir dos KPIs |
| | **Indicadores & Metas** | KPIs com polaridade, tolerância e consolidação (último, soma ou média), lançamentos mensais de meta e realizado, scorecard e gráfico de evolução |
| | **OKRs** | Objetivos e resultados-chave por ciclo, com progresso automático e nível de confiança |
| Execução | **Planos de Ação (5W2H)** | Lista, quadro kanban e cronograma (Gantt), com destaque para as ações atrasadas |
| | **Riscos Estratégicos** | Registro de riscos e matriz probabilidade × impacto |
| | **Reuniões de Análise** | Pautas, atas, decisões e próxima reunião (RAE) |
| Análises | **Relatórios & Backup** | Documento do plano em Word, pasta Excel completa e backup/restauração em JSON |
| Sistema | **Configurações** | Troca de senha, usuários e auditoria |

## Executar localmente

Rode os comandos na pasta raiz do projeto. O Streamlit só lê `.streamlit/` a partir da pasta atual.

```powershell
pip install -r requirements.txt
```

```powershell
streamlit run app.py
```

Acesso inicial: usuário **admin**, senha **velhodomal1976**. Troque a senha em *Configurações* depois do primeiro acesso.

## Banco de dados

### Postgres (Neon), recomendado

1. No painel do Neon, abra **Connect** e copie a *connection string* (pooled).
2. Copie `.streamlit/secrets.toml.example` para `.streamlit/secrets.toml` e cole a URL em `DATABASE_URL`.
3. Rode `streamlit run app.py`. As tabelas `pe_*` e o usuário admin são criados automaticamente no Neon.
4. Confira na barra lateral: deve aparecer **"Dados salvos em Neon (Postgres)"**. Em *Configurações → Banco de dados* há o botão **Testar conexão**.

Onde o app procura a URL (nesta ordem): variável de ambiente `DATABASE_URL`, `DATABASE_URL` no `secrets.toml`, `[connections.neon] url` ou `[postgres] url`. O `secrets.toml` **não é versionado** (`.gitignore`). Nunca coloque a URL no código.

Em produção, defina `REQUIRE_POSTGRES = true`. Assim, se faltar a URL, o app para com erro em vez de gravar num SQLite local.

### SQLite (local)

Sem `DATABASE_URL`, o app grava em `data/planejamento.db`, e a barra lateral avisa **"SQLite local (não vão para o Neon)"**.

### Migrar dados do SQLite para o Neon

- **Pelo app**: com o Neon ativo, *Configurações → Banco de dados → Importar SQLite → Neon*.
- **Pelo terminal**: `python scripts/migrar_sqlite_para_neon.py` (lê a URL do ambiente ou do `secrets.toml`).

Os dois caminhos **substituem** o conteúdo do Neon (inclusive usuários) e rodam numa única transação: se der erro, nada é gravado.

Todas as tabelas usam o prefixo `pe_`, então o app pode dividir o mesmo banco com o ERP sem conflito. As leituras ficam em cache, e o cache é limpo a cada gravação.

## Estrutura

```
app.py              navegação, login e layout
core/db.py          esquema (SQLAlchemy Core), conexão Neon/SQLite, cache, CRUD, backup, migração
scripts/            migrar_sqlite_para_neon.py
core/pe.py          regras: faróis de KPI, progresso de OKR, níveis de risco, opções
core/crud.py        componente CRUD padronizado (tabela + formulário em diálogo)
core/ui.py          design system (CSS, KPIs, badges, gráficos, formatação BR)
core/auth.py        autenticação PBKDF2-SHA256
views/              uma tela por arquivo
```

## Regras de cálculo

- **Atingimento do KPI**: com polaridade "maior é melhor", realizado ÷ meta. Com "menor é melhor", meta ÷ realizado.
- **Farol do KPI**:
  - verde: atingimento ≥ 100%;
  - amarelo: atingimento ≥ 100% − tolerância (padrão 10%);
  - vermelho: abaixo disso.
- **Farol do objetivo**: média dos KPIs vinculados (verde = 1, amarelo = 0,5, vermelho = 0).
  - verde: média ≥ 0,85;
  - amarelo: média ≥ 0,5;
  - vermelho: abaixo disso.
- **Progresso do KR**: (atual − inicial) ÷ (meta − inicial), limitado entre 0 e 100%. O progresso do OKR é a média dos seus KRs.
- **Nível de risco**: probabilidade × impacto (1–25).
  - Crítico: ≥ 15;
  - Alto: ≥ 8;
  - Médio: ≥ 4;
  - Baixo: abaixo de 4.

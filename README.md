# Pipeline ETL — Monitoramento de Cotação do Dólar (API Banco Central)

![Python](https://shields.io)
![Pandas](https://shields.io)
![GitHub Actions](https://shields.io)
![Status](https://shields.io)

Pipeline automatizado de **Extração, Transformação e Carregamento (ETL)** desenvolvido em Python para coletar cotações oficiais do Dólar (PTAX) diretamente da **API de Dados Abertos do Banco Central do Brasil (Olinda/BCB)**, tratar os dados e armazená-los de forma incremental e sem duplicidades.

---

## Objetivo do Projeto

Demonstrar na prática a construção de uma integração resiliente entre sistemas via API REST/OData, eliminando processos manuais de coleta e garantindo confiabilidade dos dados em execuções recorrentes.

---

## Arquitetura e Fluxo ETL

```text
[ API Banco Central (PTAX) ]
            │
            ▼  1. Extract (GET + Timeout + Retry + Rate Limit)
[ Payload JSON Bruto ]
            │
            ▼  2. Transform (Limpeza, Tipagem e Chave Única)
[ DataFrame Tratado (Pandas) ]
            │
            ▼  3. Load (Carga Idempotente + Ordenação)
[ data/indicadores.csv ]  +  [ logs/execucao.log ]
```

---

## Conceitos de Engenharia Aplicados

Este projeto implementa boas práticas essenciais para integrações em produção:

* **Consumo de API REST (`GET`):** Requisições parametrizadas utilizando dicionário de `params` e cabeçalhos `Accept: application/json`.
* **Resiliência (`Timeout` e `Retry`):** Limite de tempo de espera por requisição (`timeout=10s`) e política de até 3 retentativas automáticas com *backoff* progressivo em caso de instabilidade de rede.
* **Respeito ao Servidor (`Rate Limit`):** Pausas controladas entre chamadas para evitar bloqueios por excesso de requisições.
* **Idempotência por Chave Única:** Geração de identificador único (`id_unico = indicador + dataHoraCotacao`) e deduplicação (`keep="last"`), garantindo que múltiplas execuções no mesmo dia nunca dupliquem registros na base.
* **Observabilidade (`Logs`):** Registro estruturado em arquivo (`logs/execucao.log`) e console com data/hora, nível de severidade (`INFO`, `WARNING`, `ERROR`) e volume de registros processados.
* **Automação Agendada (`GitHub Actions`):** Workflow configurado via *cron* para execução automática 2 vezes ao dia em dias úteis, realizando *commit* dos dados e logs atualizados.

---

## Estrutura do Repositório

```text
etl-indicadores-bcb/
├── .github/
│   └── workflows/
│       └── etl_schedule.yml   # Automação agendada 2x ao dia no GitHub Actions
├── data/
│   └── indicadores.csv        # Base histórica tratada (saída do pipeline)
├── logs/
│   └── execucao.log           # Histórico de auditoria das execuções
├── src/
│   └── main.py                # Script principal do pipeline ETL
├── requirements.txt           # Dependências do projeto
└── README.md                  # Documentação do projeto
```

---

## Como Executar Localmente

1. **Clone o repositório:**
   ```bash
   git clone https://github.com
   cd etl-indicadores-bcb
   ```

2. **Crie e ative um ambiente virtual (opcional, mas recomendado):**
   ```bash
   python -m venv .venv
   # Windows:
   .venv\Scripts\activate
   # Linux/Mac:
   source .venv/bin/activate
   ```

3. **Instale as dependências:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Execute o pipeline:**
   ```bash
   python src/main.py
   ```

---

## Exemplo de Saída (`data/indicadores.csv`)

| id_unico | indicador | dataHoraCotacao | cotacaoCompra | cotacaoVenda | atualizado_em |
| :--- | :--- | :--- | :---: | :---: | :--- |
| `DÓLAR_2026-12-08 13:05:12.456` | DÓLAR | 2026-12-08 13:05:12.456 | 5.4210 | 5.4216 | 2026-12-08 18:00:02 |

---

## Fonte de Dados

* [Portal de Dados Abertos do Banco Central do Brasil — API PTAX](https://bcb.gov.br)

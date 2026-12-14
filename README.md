# Plataforma web de apoio ao pré-dimensionamento de sistemas fotovoltaicos (grupo B)

Implementação da plataforma especificada no TCC *"Desenvolvimento de uma plataforma web para
apoio ao pré-dimensionamento de sistemas fotovoltaicos conectados à rede em unidades
consumidoras do grupo B"*.

A plataforma recebe consumo, localização e parâmetros técnicos da instalação e devolve uma
configuração inicial (potência de pico, módulos, inversor, geração e retorno financeiro)
**acompanhada do memorial de cálculo completo**, com todas as premissas expostas ao usuário.

> A plataforma produz estimativas iniciais e não substitui o projeto elétrico definitivo nem a
> avaliação de profissional habilitado.

Convenções do projeto: **código em inglês**; **documentação, comentários e mensagens ao usuário em
português brasileiro**.

## Estado atual

| Parte | Situação |
|---|---|
| Backend (API REST + motor de cálculo + PDF + persistência) | ✅ concluído |
| Frontend (Vite + React 19 com React Compiler + TypeScript) | ✅ concluído |
| Protocolo de validação (MAPE contra projetos instalados e `pvlib`) | ⏳ próxima etapa |

## Arquitetura

Segue o diagrama de blocos do TCC (Figura 2), com o motor de cálculo isolado das camadas de
persistência e comunicação (RNF05):

```
backend/app/
├── domain/        Motor de cálculo — funções puras, sem I/O (RNF02, RNF05)
│   ├── consumption.py   RF03/RF04 — meses pelo mínimo e consumo faturável (Eq. 1)
│   ├── sizing.py        RF06/RF07 — potência de pico, módulos e área (Eq. 2 e 3)
│   ├── inverter.py      RF08 — compatibilidade Voc/MPPT/corrente + fases + FDI
│   ├── generation.py    RF09 — geração anual com degradação (Eq. 4) e mensal
│   ├── financial.py     RF10 — payback (Eq. 5), VPL, TIR e Fio B (Lei 14.300/2022)
│   ├── metrics.py       Eq. 6 — MAPE (protocolo de validação)
│   ├── memorial.py      RNF06 — etapas do memorial (equação, substituição, resultado)
│   └── simulation.py    Orquestração pura do fluxograma (Figura 3)
├── services/      Camada de aplicação
│   ├── irradiance/      RF05/RNF04 — NASA POWER → cache PostgreSQL → base local aproximada
│   ├── simulation_service.py   Caso de uso "Simular dimensionamento"
│   └── report/          RF11 — memorial em PDF (Jinja2 + WeasyPrint)
├── infra/         PostgreSQL (SQLAlchemy 2 + Alembic), seeds e repositórios em memória
└── api/           FastAPI (RF01/RF02 na validação de entrada), OpenAPI em /docs

frontend/src/
├── api/           Cliente fetch + tipos gerados do OpenAPI (schema.d.ts)
├── components/    Campo, alerta, abas acessíveis e gráficos em SVG puro
├── features/simulation/   Formulário, hooks (useCatalog, useSimulation) e visualizações do resultado
├── lib/           Formatação pt-BR via Intl
└── styles/        CSS puro com tema claro/escuro (light-dark())
```

### Interface web — decisões

* **Dependências de runtime: apenas `react` e `react-dom`.** Sem framework de UI, sem biblioteca
  de estado, sem router e sem biblioteca de gráficos: a aplicação tem um único fluxo
  (formulário → resultado), o estado local do React 19 (`useState`, `useTransition`) é suficiente
  e os gráficos (Figura 4 do TCC e fluxo de caixa acumulado) são SVG desenhado à mão.
* **React Compiler** (plugin oficial `babel-plugin-react-compiler` via `@rolldown/plugin-babel`,
  já que o Vite 8 é baseado em Rolldown): memoização automática — o código não usa
  `useMemo`/`useCallback`/`memo`. As regras do `eslint-plugin-react-hooks` 7 validam o que o
  compilador exige.
* **Tipos da API gerados** do OpenAPI do backend (`npm run gen:api`), garantindo que a interface
  acompanhe qualquer mudança nos esquemas Pydantic.
* Em desenvolvimento o Vite encaminha `/api` ao backend (sem CORS); em produção o nginx faz o
  mesmo (`frontend/nginx.conf`).
* Recursos: preenchimento com o estudo de caso do TCC, geolocalização do navegador, tarifa do
  catálogo ou da fatura, premissas ajustáveis, memorial completo, verificação do inversor, análise
  de sensibilidade à TD (Tabela 1 do TCC) e download do PDF.

### Requisitos do TCC → implementação

| Req. | Onde |
|---|---|
| RF01–RF02 | `api/v1/schemas.py` (`SimulationRequest`) |
| RF03–RF04 | `domain/consumption.py` |
| RF05 | `services/irradiance/` + `GET /api/v1/irradiance` |
| RF06–RF07 | `domain/sizing.py` |
| RF08 | `domain/inverter.py` |
| RF09 | `domain/generation.py` |
| RF10 | `domain/financial.py` |
| RF11 | `services/report/` + `POST /api/v1/simulations/report` |
| RNF01 (≤ 3 s) | tempo de resposta no cabeçalho `X-Process-Time-Ms`; timeout de 2,5 s na NASA POWER |
| RNF02 (determinismo) | domínio sem estado/aleatoriedade; teste `test_result_is_deterministic` |
| RNF03 (MAPE < 10 %) | `domain/metrics.py` (protocolo de validação a executar na etapa seguinte) |
| RNF04 (base externa indisponível) | cache em `irradiance_cache` + `services/irradiance/local_atlas.py` |
| RNF05 (motor independente) | `domain/` não importa nada de `infra/`, `services/` ou `api/` |
| RNF06 (memorial completo) | campo `memorial` da resposta e Seção 5 do PDF |

## Como executar (Docker)

Pré-requisitos: Docker e Docker Compose.

```bash
cp .env.example .env        # ajuste se necessário
docker compose up --build   # PostgreSQL + API (migrações e seed) + interface web (Vite com HMR)
```

- Interface web: <http://localhost:5173>
- API: <http://localhost:8000> · documentação interativa: <http://localhost:8000/docs>
- Produção da interface (nginx + build estático): `docker compose --profile prod up --build web-prod`
  → <http://localhost:8080>

| Comando | O que faz |
|---|---|
| `make test` / `make test-web` | testes do backend (pytest) / do frontend (vitest) |
| `make lint` / `make lint-web` | ruff / eslint + tsc |
| `make gen-api` | regenera `frontend/src/api/schema.d.ts` a partir do OpenAPI da API em execução |
| `make up`, `make down`, `make logs`, `make seed`, `make migrate`, `make shell` | operação do ambiente |

### Exemplo: estudo de caso do TCC (Paranaguá/PR)

```bash
curl -s -X POST localhost:8000/api/v1/simulations \
  -H 'Content-Type: application/json' \
  -d '{
    "monthly_consumption_kwh": [50, 250, 50, 280, 50, 270, 50, 260, 50, 275, 50, 260],
    "connection_type": "two_phase_three_wires",
    "location": {"latitude": -25.52, "longitude": -48.51},
    "available_area_m2": 30,
    "premises": {"installation_year": 2026, "apply_fio_b": false}
  }'
```

Resultado (resumo): consumo faturável 215,83 kWh/mês · 2,32 kWp · 4 módulos de 585 Wp · 2,34 kWp ·
9,2 m² · inversor 2 kW · geração ≈ 2.651 kWh/ano · R$ 10.764 · retorno 4,0 anos — reproduz o Quadro 4
do TCC. Para o PDF, use o mesmo corpo em `POST /api/v1/simulations/report`.

### Endpoints

| Método | Rota | Descrição |
|---|---|---|
| `GET` | `/health` | Estado da API |
| `POST` | `/api/v1/simulations` | Simulação completa com memorial (JSON) |
| `POST` | `/api/v1/simulations/report` | Memorial de cálculo em PDF |
| `GET` | `/api/v1/irradiance?latitude=&longitude=` | HSP mensais/anual e fonte |
| `GET` | `/api/v1/catalog/modules` · `/inverters` · `/tariffs` · `/connection-types` | Catálogos |

Erros de validação e restrições do cálculo (área insuficiente, nenhum inversor compatível, todos os
meses pelo mínimo) retornam **422** com `code` e mensagem em português.

## Premissas ajustáveis (`premises`)

| Campo | Padrão | Observação |
|---|---|---|
| `performance_ratio` | 0,78 | taxa de desempenho (TD), faixa típica 0,70–0,80 |
| `degradation_rate` | 0,005 | mediana de Jordan e Kurtz (2013) |
| `analysis_years` | 25 | horizonte do fluxo de caixa |
| `cost_per_kwp_brl` | 4.600 | custo de referência de mercado |
| `discount_rate` | 0,10 | taxa mínima de atratividade para o VPL |
| `apply_fio_b` | `true` | cobrança progressiva da TUSD Fio B (Lei 14.300/2022, art. 27) |
| `installation_year` | ano corrente | define o percentual do Fio B |
| `min/max_ambient_temp_c` | 0 / 40 °C | extremos para Voc a frio e Vmp a quente (modelo NOCT) |
| `min/max_dc_ac_ratio` | 0,8 / 1,35 | fator de sobredimensionamento aceito do inversor |

## Dados de catálogo e contingência

- `backend/app/infra/seed_data/*.json`: módulos, inversores e tarifas de **referência** (valores
  típicos de mercado; o módulo `ref-mono-585` e a tarifa `copel-b1-2026` reproduzem o estudo de
  caso). Substitua/complemente com folhas de dados reais e rode `make seed`.
- `backend/app/services/irradiance/data/local_atlas.json`: base local usada apenas quando a NASA
  POWER falha e não há cache. Contém Paranaguá (SunData/CRESESB, do TCC) e capitais com **médias
  anuais aproximadas** — o resultado é sinalizado como aproximado ao usuário. Deve ser substituída
  pela extração oficial do Atlas Brasileiro de Energia Solar.

## Limitações conhecidas (registradas no TCC)

Sem sombreamento, orientação e inclinação (irradiância no plano horizontal); custos de referência;
sem O&M, troca de inversor ou reajuste tarifário; créditos excedentes não valorados; toda a energia
compensada tratada como injetada (hipótese conservadora para o Fio B).

## Próximos passos

1. Protocolo de validação (Seção 3.5): amostra de projetos instalados, MAPE < 10 % e confronto
   com a `pvlib`.
2. Extração oficial do Atlas para a base local e catálogos com equipamentos reais.
3. Busca de endereço/CEP para obter as coordenadas sem depender da geolocalização.

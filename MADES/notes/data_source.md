# Dicionário de Dados 

## 1. Variáveis Brutas (Dataset Base)
Coleta direta via APIs `yfinance`, `fredapi`, `bank of England`, `bank of Canada`, `banco central do Brasil`, `statistics Canada`


| País/Bloco    | Categoria     | Variável                     | Código / Série         | Fonte dos dados         | Frequência    |
| ------------- | ------------- | ---------------------------- | ---------------------- | ----------------------- | ------------- |
| EUA           | Juros         | Fed Funds Rate               | `FEDFUNDS` / `DFF`     | FRED                    | Mensal/Diária |
| EUA           | Inflação      | US CPI                       | `CPIAUCSL`             | FRED                    | Mensal        |
| EUA           | Câmbio        | DXY                          | `DX-Y.NYB`             | yfinance                | Diária        |
| EUA           | Mercado       | Nasdaq-100                   | `^NDX`                 | yfinance                | Diária        |
| EUA           | Juros/Mercado | US 10-Year Treasury Yield    | `DGS10`                | FRED                    | Diária        |
| Alemanha      | Juros         | ECB Main Ref Rate            | `ECBMRRFR`             | FRED                    | Diária        |
| Alemanha      | Inflação      | Germany CPI                  | `DEUCPIALLMINMEI`      | FRED                    | Mensal        |
| Alemanha      | Mercado       | DAX                          | `^GDAXI`               | yfinance                | Diária        |
| França        | Juros         | ECB Main Ref Rate            | `ECBMRRFR`             | FRED                    | Diária        |
| França        | Inflação      | France CPI                   | `FRACPIALLMINMEI`      | FRED                    | Mensal        |
| França        | Mercado       | CAC 40                       | `^FCHI`                | yfinance                | Diária        |
| Itália        | Juros         | ECB Main Ref Rate            | `ECBMRRFR`             | FRED                    | Diária        |
| Itália        | Inflação      | Italy CPI                    | `ITACPIALLMINMEI`      | FRED                    | Mensal        |
| Itália        | Mercado       | FTSE MIB                     | `FTSEMIB.MI`           | yfinance                | Diária        |
| Reino Unido   | Juros         | BOE Official Rate            | `IUDBEDR`              | Bank of England         | Diária        |
| Reino Unido   | Inflação      | UK CPI                       | `GBRCPIALLMINMEI`      | FRED                    | Mensal        |
| Reino Unido   | Mercado       | FTSE 100                     | `^FTSE`                | yfinance                | Diária        |
| Reino Unido   | Câmbio        | GBP/USD                      | `GBPUSD=X`             | yfinance                | Diária        |
| Canadá        | Juros         | BOC Target Rate              | `V39079`               | Bank of Canada          | Diária        |
| Canadá        | Inflação      | Canada CPI                   | `18-10-0004-01`        | Statistics Canada       | Mensal        |
| Canadá        | Mercado       | S&P/TSX                      | `^GSPTSE`              | yfinance                | Diária        |
| Canadá        | Câmbio        | USD/CAD                      | `USDCAD=X`             | yfinance                | Diária        |
| Japão         | Juros         | Japan 3-Month Interbank Rate | `IR3TIB01JPM156N`      | FRED/OECD               | Mensal        |
| Japão         | Inflação      | Japan CPI                    | `JPNCPIALLMINMEI`      | FRED/OECD               | Mensal        |
| Japão         | Mercado       | Nikkei 225                   | `^N225`                | yfinance                | Diária        |
| Japão         | Câmbio        | USD/JPY                      | `USDJPY=X`             | yfinance                | Diária        |
| China         | Juros         | China 3-Month Interbank Rate | `IR3TIB01CNM156N`      | FRED/OECD               | Mensal        |
| China         | Inflação      | China CPI                    | `CHNCPIALLMINMEI`      | FRED/OECD               | Mensal        |
| China         | Câmbio        | USD/CNY                      | `USDCNY=X`             | yfinance                | Diária        |
| Índia         | Juros         | India Call Money Rate        | `IRSTCI01INM156N`      | FRED/OECD               | Mensal        |
| Índia         | Inflação      | India CPI                    | `CPI: Total for India` | FRED/OECD               | Mensal        |
| Índia         | Mercado       | NIFTY 50                     | `^NSEI`                | yfinance                | Diária        |
| Brasil        | Juros         | Selic Policy Rate            | `432`                  | Banco Central do Brasil | Diária        |
| Brasil        | Inflação      | Brazil CPI / IPCA            | `BRACPIALLMINMEI`      | FRED/OECD               | Mensal        |
| Brasil        | Mercado       | IBOVESPA                     | `^BVSP`                | yfinance                | Diária        |
| Brasil        | Câmbio        | USD/BRL                      | `USDBRL=X`             | yfinance                | Diária        |
| África do Sul | Juros         | South Africa Call Money Rate | `IRSTCI01ZAM156N`      | FRED/OECD               | Mensal        |
| África do Sul | Inflação      | South Africa CPI             | `ZAFCPIALLMINMEI`      | FRED/OECD               | Mensal        |
| África do Sul | Câmbio        | USD/ZAR                      | `USDZAR=X`             | yfinance                | Diária        |
| Alvo          | Cripto        | Bitcoin (OHLCV)              | `BTC-USD`              | yfinance                | Diária        |


---

## 2. Data Cleaning
*   **Calendário:** o do BTC (diário, 7 dias por semana). Mercados fechados e séries mensais são preenchidos com forward fill.
*   **Defasagem de publicação (anti-vazamento):** cada série macro é deslocada pelo tempo até a sua divulgação (`PUBLICATION_LAGS` em `config.py`): CPI dos EUA 45 dias, demais CPIs 55, médias mensais de juros 32–35, séries diárias do FRED 1. Sem isso, o CPI de janeiro aparecia em 01/01.
*   **Nulos:** a limpeza remove as linhas iniciais nulas (feriado de 2016). A defasagem é aplicada depois, num único lugar (`to_point_in_time`), e as primeiras linhas das séries defasadas ficam com NaN como período de aquecimento (convenção #26 do `pipeline3.md`).
*   **Notícias (GDELT):** duplicatas removidas por URL; tom ajustado pela média histórica (só passada) de cada fonte; agregação por dia UTC (`news_daily.csv`) e por hora UTC (`news_hourly.csv`).
*   Detalhes e justificativas: `pipeline2.md` e `pipeline3.md`.


## 3. Feature Engineering
> Implementação em `sources/modeling/features.py`. Os indicadores foram implementados à mão (sem a biblioteca `ta`, prevista no planejamento). Regra geral: toda feature da linha *t* usa só informação disponível até as 24h UTC de *t*.

### A. Bitcoin (17 features)
*   **Retornos logarítmicos:** do dia, defasados ($T-1$ e $T-2$), de 7 e de 30 dias.
    $$r_t = \ln(P_t / P_{t-1})$$
*   **Volatilidade realizada** de 1, 7 e 30 dias (os componentes do modelo HAR), volatilidade de Parkinson (amplitude máxima−mínima) e volatilidade só dos dias de queda (7 dias).
*   **Volume:** variação diária e z-score em relação aos 30 dias anteriores.
*   **Indicadores técnicos:** distância do preço às médias móveis de 7 e 14 dias, RSI de 14 dias, posição nas Bandas de Bollinger de 20 dias (%B) e queda em relação ao máximo de 365 dias.

### B. Mercado e macro (60 features)
*   **Bolsas e câmbio:** retornos de 1 e 5 dias de 9 índices e 7 pares de moedas; retorno médio e volatilidade de 30 dias das bolsas globais e da Nasdaq.
*   **Juros:** variação em 90 dias de cada taxa, variação de 5 dias do juro de 10 anos dos EUA e inclinação da curva americana (10 anos − Fed Funds). Os **níveis** de juros ficam fora dos modelos (mudam de patamar entre regimes; ver `pipeline2.md` #17).
*   **Inflação:** variação em 12 meses de cada CPI (já com a defasagem de publicação) e a média global.
*   **Calendário:** indicador de fim de semana.

### C. Notícias diárias
*   Tom ponderado pelo número de notícias em janelas de 1, 3, 7 e 30 dias; z-score do tom (90 dias); momento do tom (3 dias − 30 dias); volume de notícias (log e z-score); participação de notícias negativas e positivas; dispersão do tom; participação, tom e z-score do volume de cada um dos 11 clusters.
*   Na comparação final (base B), usa-se um núcleo de 10 dessas features, sem os clusters (`NEWS_DAILY_CORE`).

### D. Notícias horárias (10 features, base C)
*   Construídas a partir de `news_hourly.csv`, mas na escala **diária** (`hourly_news_features`): tom das últimas 3h e 6h antes das 24h UTC, tom tardio menos o do dia, tendência intradiária (2ª metade − 1ª), participação das últimas 6h no volume, pior e melhor hora (horas com ≥ 2 notícias), fração de horas com notícia, concentração no pico e horas desde a última notícia.

### E. Conjuntos usados na modelagem final
*   **A** = Bitcoin + mercado/macro (77 features); **B** = A + notícias diárias; **C** = A + notícias horárias. Na volatilidade, A = HAR + 6 variáveis de mercado. Detalhes em `pipeline3.md` (#27).

---

## 4. Definição da Variável Alvo (Target)
O modelo fará a previsão de classes usando o retorno de $T+1$ do Bitcoin, calculado pela fórmula:
$$R_{t+1} = \frac{P_{t+1} - P_t}{P_t}$$

As classes serão definidas com base em um threshold ($\tau$) matemático:
*   **Classe 1 (Compra):** Se $R_{t+1} > \tau$
*   **Classe -1 (Venda):** Se $R_{t+1} < -\tau$
*   **Classe 0 (Manter):** Se $-\tau \le R_{t+1} \le \tau$

Esse threshold será definido primeiramente como a soma das taxas da corretora (fees) + custo de execução da ordem (slippage). Depois disso, vamos testar esse threshold baseline com variações, treinando modelos em cada um deles para selecionar aquele que entregar o melhor desempenho financeiro.

**Definido (22/10):** $\tau = 0{,}30\%$ = 2 × (0,10% de taxa + 0,05% de slippage), uma operação de ida e volta. Variações testadas: 0,1%, 0,5% e 1%. Alvos adicionais: direção binária ($R_{t+1} > 0$) e log da volatilidade realizada dos próximos 7 dias.

> **⚠️ Alerta de Prevenção de Data Leakage:** Todas as colunas com dados do futuro ($T+1$) serão removidas do dataset de treinamento antes da modelagem.

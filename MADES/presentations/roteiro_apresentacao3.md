# Roteiro da apresentação final (apresentação 3)

Arquivo: `MADES/presentations/apresentação3.pptx` (22 slides: 19 principais e 3 de reserva).
Duração: cerca de 30 minutos (de 1,5 a 2 minutos por slide) mais as perguntas.
A fala de cada slide também está nas **notas do apresentador** do .pptx.

Convenções deste roteiro:

- **Fala**: o que dizer (um resumo; o texto completo está nas notas).
- **Elementos do slide**: cada número, variável ou gráfico, com o que significa.
- **Onde está no código**: arquivo, função e linha. Os caminhos são relativos a `MADES/sources/`.
- Os números vêm de `results/*.csv`, gerados por `python -m modeling.nested_walk_forward`,
  `python -m modeling.news_ablation` e `python -m modeling.final_model`.

> **Fonte dos títulos:** Bebas Neue (Google Fonts). Quem for apresentar precisa tê-la instalada.
> Se não tiver, apresente a partir de um PDF exportado de uma máquina que tenha a fonte,
> porque o PowerPoint troca a fonte e os títulos ficam mais largos.

---

## Linha do tempo da apresentação

| Bloco | Slides | Tempo | Mensagem |
|---|---|---|---|
| Contexto | 1–3 | 4 min | De onde viemos e qual pergunta respondemos |
| Dados e método | 4–5, 7–9 | 9 min | Dados, pipeline sem vazamento, notícias por hora e desenho do teste |
| O que já sabíamos | 6 | 2 min | Entrega 2: o preço se move antes da notícia |
| Resultados | 10–15 | 11 min | Risco previsível, direção não, notícias sem ganho, falso positivo e dinheiro |
| Conclusão | 16–19 | 4 min | Proposta × resultado, conclusões, limitações e perguntas |
| Reserva | 20–22 | — | Só se perguntarem |

---

## Glossário (para responder a qualquer pergunta)

| Termo | Explicação simples | Onde está |
|---|---|---|
| **Volatilidade realizada (7 dias)** | Quanto o BTC oscilou: raiz da média dos retornos diários ao quadrado de t+1 a t+7, em log. É o alvo `target_logvol_7d`. | `modeling/features.py`, `build_targets` (L193) |
| **Anualizada / "75% ao ano"** | Volatilidade diária × √365 × 100. | `models.py`, `volatility_ranking_metrics` (L99) |
| **HAR** | *Heterogeneous AutoRegressive* (Corsi, 2009): prevê a volatilidade futura pela volatilidade de 1, 7 e 30 dias (`btc_rv_1d`, `btc_rv_7d`, `btc_rv_30d`). A ideia é que investidores de prazos diferentes reagem a horizontes diferentes. | `models.py`, `HAR_COLS` (L44) |
| **HAR-X** | HAR mais 6 variáveis de mercado (`mercado_vol`): Parkinson de 7 dias, volatilidade de queda de 7 dias, z-score do volume, volatilidade de 30 dias da Nasdaq e das bolsas globais e fim de semana. É uma regressão Ridge (α = 10) sobre o log da volatilidade. | `features.py`, `build_dataset` (L233); `models.py`, `RIDGE_ALPHA` (L24) e `volatility_walk_forward` (L51) |
| **GARCH(1,1)-t** | Modelo clássico de volatilidade: a variância de hoje depende do choque de ontem e da variância de ontem, com erros de cauda pesada (t de Student). | `models.py`, `garch_forecast` (L177) |
| **Persistência** | Prever que a próxima semana terá a mesma volatilidade da última. | `nested_walk_forward.py`, `VOL_MODELS` (L56) |
| **Média do último ano** | Média do alvo nos últimos 365 dias já conhecidos (com defasagem de 7 dias, porque o alvo só é conhecido em t+7). | `models.py`, `recent_benchmark` (L135) |
| **R² vs. referência** | 1 − erro do modelo / erro da referência. 0 = empata com a referência; positivo = ganha dela. | `models.py`, `r2_vs` (L144) |
| **R² vs. média histórica (0,31)** | Mesmo R², com a média do treino como referência. Fica inflado, porque a média do treino não acompanha o nível de cada ano. | `nested_vol_resumo.csv` |
| **QLIKE** | Perda padrão para volatilidade (Patton, 2011): σ²/h − log(σ²/h) − 1. Vale 0 se a previsão é perfeita e pune mais quem subestima o risco. | `models.py`, `qlike` (L124) |
| **Diebold-Mariano (DM)** | Teste para saber se o erro de um modelo é menor que o de outro, dia a dia, corrigindo a autocorrelação (h = 7). | `models.py`, `dm_test` (L149) |
| **AUC** | Chance de o modelo dar nota maior a um dia de alta do que a um dia de queda. 0,5 = moeda; 1 = perfeito. | `models.py`, `direction_metrics` (L240) |
| **AUC dentro de cada ano** | AUC calculada separadamente em cada ano de teste e depois a média. Evita que a diferença entre anos calmos e turbulentos infle a métrica. | `nested_por_ano.csv`; `models.py` (L99) |
| **Acurácia balanceada** | Média do acerto em cada classe (compra, manter, venda). O acaso dá 1/3 = 0,33. | `models.py`, `delta_metric` (L292) |
| **τ = 0,30%** | Limiar do compra/manter/venda: compra se o retorno de amanhã for > +0,30%, venda se for < −0,30%, mantém no meio. É o custo de ida e volta (2 × 0,15%). | `features.py`, `TAU_DEFAULT` (L22) |
| **Logística / LightGBM** | Os dois classificadores: um linear e um de árvores com *boosting*. Hiperparâmetros fixos. | `models.py`, `_logit` (L202) e `_lgbm_clf` (L207) |
| **Walk-forward** | Treinar só com o passado e prever o ano seguinte, repetindo ano a ano. | `models.py`, `walk_forward_splits` (L27) |
| **Walk-forward aninhado** | Igual ao anterior, mas a *escolha* do modelo (com ou sem notícias, qual algoritmo) também é refeita a cada ano, só com os anos anteriores. | `nested_walk_forward.py`, `nested_selection` (L63), `OUTER_YEARS` (L51) |
| **Embargo de 7 dias** | Intervalo entre o treino e o teste, porque o alvo de volatilidade olha 7 dias para frente. | `models.py`, `EMBARGO_DAYS` (L20) |
| **Teste pareado / bootstrap em blocos** | Os modelos são comparados nos mesmos dias. O intervalo de confiança vem de reamostrar blocos de 30 dias, o que preserva a dependência temporal. | `models.py`, `_block_indices` (L266), `delta_auc` (L271) |
| **Correção de Holm** | Quando se fazem muitos testes, alguns dão p < 0,05 por acaso. Holm ajusta os p-valores para controlar isso. | `models.py`, `holm` (L315) |
| **Regimes (tipos de mercado)** | Volatilidade alta/baixa: volatilidade de 30 dias acima ou abaixo da sua mediana do último ano. Tendência de alta/queda: preço acima ou abaixo da média móvel de 200 dias. Ambos usam só informação disponível no dia. | `nested_walk_forward.py`, `regimes` (L188) |
| **Choque de tom** | Dia em que o tom médio das notícias fica a mais de 2 desvios-padrão da média dos 90 dias anteriores (`news_tone_z90`), com ao menos 5 notícias e 10 dias de intervalo entre choques. | `event_study.py`, `detect_events` (L15) |
| **CAR (retorno anormal acumulado)** | Retorno do BTC menos o retorno médio da janela de estimação (de 120 a 11 dias antes), somado ao longo dos dias. | `event_study.py`, `abnormal_returns` (L35) |
| **Teste com datas sorteadas** | Sorteamos 1.000 conjuntos de datas sem choque e vemos em quantos a alta é igual ou maior. Esse é o p-valor. No código, a função se chama `placebo_test`; na fala, diga "datas sorteadas ao acaso". | `event_study.py` (L68) |
| **Granger** | Testa se o passado de X ajuda a prever Y além do passado do próprio Y. Não é causalidade, é precedência. | `notebooks/integrated_eda.ipynb`, §5 |
| **Defasagem de publicação** | Cada série macro entra na base só na data em que foi divulgada (por exemplo, CPI dos EUA com 45 dias). | `data_collection/config.py`, `PUBLICATION_LAGS` (L101); `struc_data_processing.py`, `to_point_in_time` (L184) |
| **Sharpe** | Retorno médio / desvio-padrão, anualizado (× √365). | `models.py`, `performance` (L352) |
| **Buy & hold** | Comprar e manter o ano todo. | `final_model.py`, `run_backtest` (L99) |

---

## Slide a slide

### 1. Capa — "MADES: o que dá para prever no Bitcoin, e o que as notícias realmente acrescentam" (30 s)

**Fala:** apresentar a equipe e dizer que esta é a entrega final. Dar a resposta logo no começo: o risco é previsível, a direção quase não, e as notícias chegam depois do preço.

**Elementos:** MADES = *Market Analysis Driven by Event Studies*, o nome vindo da entrega 1. "5 anos fora da amostra" = teste de 2021 a 2025 (slide 9).

---

### 2. "Três entregas: a pergunta ficou mais precisa a cada etapa" (1,5 min)

**Fala:** contar a linha do tempo.
- Entrega 1 (17/09): a proposta ampla.
- Entrega 2 (29/10): base unificada e sem vazamento. A exploração mostrou que as notícias diárias reagem ao preço, e surgiu a pergunta "e por hora?".
- Novembro: notícias por hora, comparação com e sem notícias e robustez.
- Hoje: a resposta.

**Elementos:** as datas vêm das apresentações 1 e 2 (`MADES/presentations/apresentação1.pptx` e `apresentação2.pptx`). "4 tipos de mercado" = regimes do slide 9.

---

### 3. "A notícia chega antes do preço ou depois dele?" (1,5 min)

**Fala:** existem produtos baseados em análise de sentimento, mas, se a notícia vem depois do preço, ela só descreve o passado. Apresentar os 4 erros comuns e a proteção que adotamos contra cada um. Fechar com a pergunta central: depois do que o mercado já mostra, as notícias acrescentam poder de previsão?

**Elementos (as 4 proteções):**
1. Defasagem de publicação → `config.py`, `PUBLICATION_LAGS` (detalhe no slide 5).
2. Escolha só com os anos anteriores → walk-forward aninhado (slide 9).
3. Holm → `models.py`, `holm` (L315).
4. 5 anos e 4 tipos de mercado → `nested_walk_forward.py` (slides 9 e 11).

---

### 4. "Duas fontes heterogêneas: 11 países e 79 mil notícias" (1,5 min)

**Fala:** são duas trilhas de dados. A estruturada tem mercado e macro de 11 países. A não estruturada tem notícias do GDELT. O desafio é alinhar três frequências (mensal, diária e horária) sem vazamento.

**Elementos:**
- **43 séries**: BTC (abertura, máxima, mínima, fechamento e volume), 9 índices de ações, 7 câmbios, 11 taxas de juros e 11 CPIs. A lista está em `data_collection/config.py`, e os nomes usados na modelagem em `modeling/features.py` L12–17 (`INDICES`, `FX`, `RATES`, `CPIS`).
- **11 países**: G8 e BRICS, sem a Rússia.
- **3.650 dias**: de 2016 a 2025, calendário diário do BTC (todos os dias, inclusive fins de semana).
- **79.186 notícias** únicas de **5 veículos** (Bloomberg, Reuters, CoinDesk, Cointelegraph e The Block), coletadas via GDELT/BigQuery → `data_collection/nlp_collector.py` (L51, lista de fontes).
- **11 temas**: clusters de temas do GDELT → `data_processing/nlp_processing.py`; arquivo `data/news_clusters.csv`.
- **Tom**: nota de sentimento que o próprio GDELT calcula para cada notícia.

**Atenção (pergunta possível):** a distribuição entre os veículos é muito desigual. Contagem por ano em `data/dados_bitcoin_gdelt_limpos*.csv`:
- The Block tem **1 notícia** só, então na prática são 4 veículos;
- a CoinDesk tem 151 notícias em 2021 e 0 em 2022;
- a Bloomberg tem menos de 100 por ano de 2019 a 2021;
- a Reuters cai de 5.640 (2021) para cerca de 500 em 2022 e menos depois.

Por isso o tom é ajustado pela fonte e o volume é usado em z-score. Se perguntarem, diga "5 veículos consultados, 4 com volume relevante".

---

### 5. "Seis etapas, cada uma feita para evitar um resultado falso" (1,5 min)

**Fala:** cada etapa tem um script. O exemplo da etapa 2 é o CPI, que entrava na base 45 dias antes de existir. As etapas 1 a 4 foram mostradas na entrega 2; as etapas 5 e 6 são novas.

**Elementos:**
- Etapa 1, coleta: `data_collection/` (dados publicados no HuggingFace).
- Etapa 2, anti-vazamento: `struc_data_processing.py`, `to_point_in_time` (L184), com as defasagens de `config.py`, `PUBLICATION_LAGS` (L101): 45 dias (CPI dos EUA), 55 (demais CPIs) e 32 a 35 (juros mensais).
- Etapa 3, notícias: tom ajustado pela fonte (cada veículo tem um tom médio diferente), 11 temas e agregação diária e horária → `nlp_processing.py` (`run_hour`, L325).
- Etapa 4, exploração: `notebooks/integrated_eda.ipynb`.
- Etapa 5, com × sem notícias: `modeling/news_ablation.py`.
- Etapa 6, robustez: `modeling/nested_walk_forward.py`.
- O registro de todas as decisões está em `pipeline3.md`, na raiz do repositório.

---

### 6. "Primeira pista: o preço se move antes da notícia" (2 min)

**Fala:** é o resultado da entrega 2 que motivou o resto do trabalho. Nos choques positivos de tom, o BTC já tinha subido 4,3% nos 5 dias anteriores, e nada acontece depois. O Granger aponta o mesmo.

**Gráfico:** retorno anormal acumulado (CAR) do BTC de 5 dias antes a 10 dias depois do choque (dia 0).
- Linha teal: choques positivos (n = 31). Linha laranja: choques negativos (n = 58).
- As faixas são o intervalo de confiança de 95%. A faixa sombreada à esquerda marca os 5 dias antes do choque.
- Gerado por `modeling/presentation_figures.py`, `fig_eventos` (L104) → `results/fig_apres3_05_eventos.png`.

**Números:**
- **+4,3%**: CAR de −5 a −1 nos choques positivos. **p = 0,004**: só 0,4% das 1.000 datas sorteadas tiveram alta igual ou maior → `event_study.py` (L68), chamado com `n_iter=1000` em `presentation_figures.py` L120.
- **p < 0,001 (Granger)**: o retorno do BTC antecede o tom. No sentido contrário, o tom antecedendo o retorno, p fica entre 0,28 e 0,74, sem significância → `integrated_eda.ipynb`, §5.
- **0 de 11**: nenhum tema de notícia antecipa o preço. São 22 testes: para cada um dos 11 temas, (1) tom de 7 dias × retorno de t+1 e (2) volume anormal × |retorno| de t+1, com correlação de Spearman e Holm. Os menores ρ ficam entre −0,04 e −0,06 → `integrated_eda.ipynb`, §9 (H13).

**Atenção:** não use a palavra "placebo". Diga "comparamos com 1.000 datas sorteadas ao acaso".

---

### 7. "Notícias por hora: quando a notícia saiu, não só o tom" (2 min)

**Fala:** respondemos a pergunta da entrega 2. Uma notícia ruim às 22h pode pesar no dia seguinte de um jeito que a média do dia esconde. Não fizemos um modelo horário porque isso mudaria o alvo e a comparação deixaria de ser justa. Em vez disso, transformamos a informação horária em 10 variáveis diárias.

**Diagrama:** como o dia t (UTC) é dividido: 1ª metade (0–12h), 2ª metade (12–24h), últimas 6h (18–24h) e últimas 3h (21–24h). O alvo é o retorno de t+1, então só entram notícias até as 24h de t.

**Números:**
- **79.615 horas** na base horária; **61%** delas sem nenhuma notícia → `data/news_hourly.csv`, gerado por `nlp_processing.py` (`run_hour`, L325; `hourly_features`, L265).
- **10 variáveis** → `modeling/features.py`, `hourly_news_features` (L138):

| Grupo no slide | Variáveis (`newsh_*`) | O que medem |
|---|---|---|
| Tom no fim do dia (3) | `tone_last3h`, `tone_last6h`, `late_minus_day` | Tom das últimas 3h e 6h; tom das últimas 6h menos o do dia inteiro |
| Mudança ao longo do dia (1) | `intraday_trend` | Tom da 2ª metade menos o da 1ª |
| Extremos (2) | `worst_hour_tone`, `best_hour_tone` | Pior e melhor hora do dia (só horas com ≥ 2 notícias) |
| Atenção (4) | `hours_with_news`, `burst_share`, `late_count_share`, `hours_since_last` | Fração de horas com notícia; peso da hora de pico; fração das notícias nas últimas 6h; horas desde a última notícia (máximo de 72) |

- Decisões 21 a 23 do `pipeline3.md`.

---

### 8. "O teste: mesmos modelos e mesmo alvo, com e sem notícias" (2 min)

**Fala:** é uma comparação controlada, em que só muda o conjunto de variáveis. B e C têm o mesmo tamanho, então comparar dia contra hora é justo. A regra foi fixada antes de rodar.

**Elementos:**
- **A, sem notícias, 77 variáveis**: `btc` (retornos, volatilidade, volume, RSI, Bollinger) + `mercado_macro` (bolsas, câmbio, variação de juros e CPI dos 11 países) → `features.py`, `btc_features` (L40), `market_macro_features` (L73). Os níveis de juros ficam de fora; só entram as variações.
- **B = A + 10 notícias diárias (87)**: `NEWS_DAILY_CORE` (`features.py` L133), com volume (`news_log_count`, `news_count_z30`), tom de 1, 3 e 7 dias, `news_tone_z90`, momento do tom, % negativas e positivas em 7 dias e dispersão do tom.
- **C = A + 10 notícias por hora (87)**: as do slide 7.
- Também testamos **B+C** (as duas juntas). Aparece nos CSVs, mas não no slide.
- **Na volatilidade**, A = HAR + 6 de mercado (`mercado_vol`); B e C ficam com 16 variáveis cada → `news_ablation.py`, `feature_sets` (L54).
- **Três tarefas** → `features.py`, `build_targets` (L193):
  - volatilidade dos próximos 7 dias (`target_logvol_7d`), com HAR-X;
  - direção do dia seguinte (`target_up`), com logística e LightGBM;
  - compra/manter/venda (`target_class`), com τ = 0,30%.
- **Regra**: as notícias só entram se vencerem A com p < 0,05 após Holm → `news_ablation.py`, `decide` (L193), `ALPHA` (L50).

---

### 9. "Testamos em 5 anos, escolhendo o modelo só com o passado" (2 min)

**Fala:** um único ano de teste pode ser atípico. 2021 teve volatilidade de 75% ao ano e 2025, de 38%. Por isso, cada ano de 2021 a 2025 é testado com o modelo escolhido só com os anos anteriores. Além disso, separamos os dias por tipo de mercado.

**Gráfico (esquema):** cada linha é um ano de teste. Os quadrados claros são os anos usados para escolher o modelo; o escuro é o ano de teste, avaliado uma única vez. O "vol." dentro do quadrado é a volatilidade média anualizada do BTC naquele ano → `presentation_figures.py`, `fig_walk_forward` (L169).

**Números:**
- **~1.820 dias de teste** (1.819 com o alvo de volatilidade disponível), embargo de 7 dias.
- **45% / 55%**: dias de teste com volatilidade alta e baixa. **61% / 39%**: tendência de alta e de queda → `results/regime_dias.csv`; `nested_walk_forward.py`, `regimes` (L188).

---

### 10. "A volatilidade é previsível: o HAR-X vence em 4 de 5 anos" (2 min)

**Fala:** o HAR-X ganha da média do último ano em 4 de 5 anos (só perde em 2023) e o GARCH perde na maioria dos anos. Explicar os dois R²: 0,31 contra a média histórica, mas parte disso só acompanha o nível do ano; o ganho real é 0,10 contra a média do último ano, significativo pelo Diebold-Mariano.

**Gráfico:** R² contra a média do último ano, por ano de teste. Teal = HAR-X, cinza = GARCH; a linha do zero é empatar com a média. Valores do HAR-X: +0,45 (2021), +0,11 (2022), −0,15 (2023), +0,16 (2024), +0,02 (2025), +0,10 (2021–2025) → `results/nested_por_ano.csv`; `presentation_figures.py`, `fig_vol_por_ano` (L206).

**Tabela** (`results/nested_vol_resumo.csv`):

| Modelo | R² vs. média do último ano | QLIKE |
|---|---|---|
| Média do último ano | 0 (por definição) | 0,534 |
| Persistência | −0,32 | 0,979 |
| GARCH(1,1)-t | −0,10 | 0,438 |
| HAR | 0,09 | 0,463 |
| HAR-X (final) | 0,10 | 0,449 |

**Testes** (`results/nested_vol_testes.csv`; `models.py`, `dm_test`):
- contra a média do último ano: p = 0,035 (erro quadrático) e 0,047 (QLIKE);
- contra o GARCH: erro quadrático menor (p < 0,001), empate na QLIKE (p = 0,52).

**Pergunta provável: "o GARCH tem QLIKE menor (0,438 contra 0,449)?"** Tem, mas a diferença não é significativa (p = 0,52). No erro quadrático, o HAR-X é muito melhor, e no R² o GARCH perde da média recente.

---

### 11. "Na turbulência, o modelo erra quase metade a menos" (1,5 min)

**Fala:** separando os dias por tipo de mercado, o modelo ajuda justamente quando o risco importa: na volatilidade alta, o erro cai 47%. Na volatilidade baixa, a média do último ano é tão boa quanto o modelo.

**Gráfico:** QLIKE do HAR-X (teal) e da média do último ano (cinza) em cada regime → `results/regime_vol.csv`; `presentation_figures.py`, `fig_regime_qlike` (L242).

**Números:**
- Volatilidade alta: 0,624 → 0,333, ou seja, 1 − 0,333 / 0,624 = **−47%**.
- Volatilidade baixa: 0,462 (média) contra 0,544 (HAR-X).
- Tendência de alta: 0,377 contra 0,566 (HAR-X melhor). Tendência de queda: 0,563 contra 0,485 (média melhor).

---

### 12. "Direção é quase cara ou coroa; o risco é 3x mais previsível" (2 min)

**Fala:** a AUC da direção é 0,53. É acima de 0,5 nos 5 anos, mas pequena. Para comparar na mesma régua, transformamos a volatilidade em sim ou não ("a semana será mais agitada que a mediana do ano?"): o ganho sobre o acaso é +0,11 para o risco e +0,03 para a direção. A direção já está no preço, mas o risco tem memória.

**Gráfico:** barras = ganho médio sobre o acaso (AUC − 0,5) nos 5 anos; círculos = cada ano → `presentation_figures.py`, `fig_vol_vs_direcao` (L279).

**Números:**
- **0,53**: AUC do LightGBM A (IC 95% de 0,506 a 0,552). Por ano: 0,549 / 0,504 / 0,551 / 0,525 / 0,531 → `results/nested_dir_resumo.csv`, `nested_por_ano.csv`.
- **0,38**: acurácia balanceada no compra/manter/venda (acaso = 0,33) → `results/nested_3classes_resumo.csv`.
- **+0,11 contra +0,03**: risco (AUC dentro de cada ano do HAR-X = 0,61) contra direção (0,53) → `nested_vol_resumo.csv` (`auc_mediana_media_dos_anos`).

---

### 13. "Notícias, diárias ou por hora, não melhoram nenhum modelo" (2 min)

**Fala:** é a resposta à pergunta central. Cada célula compara o modelo com notícias contra o mesmo modelo sem notícias, nos mesmos dias. Nenhuma célula é "melhor"; três são "pior", e duas delas com as notícias por hora. Por tipo de mercado também não há ganho (reserva, slide 21).

**Gráfico (matriz):**
- Linhas: tarefa e métrica. Colunas: B (diárias) e C (horárias).
- "igual" = diferença não significativa após Holm; "PIOR" = significativamente pior; Δ = diferença em relação a A.
- Volatilidade: QLIKE B pior (p Holm = 0,001), C no limite (0,060); erro quadrático C pior (0,004).
- Direção LightGBM: C pior (Δ = −0,019; p Holm = 0,012).
- Fontes: `results/nested_vol_testes.csv`, `nested_dir_delta.csv`, `nested_3classes_delta.csv`; `nested_walk_forward.py`, `vol_tests` (L112), `dir_deltas` (L132), `cv_deltas` (L154); `presentation_figures.py`, `fig_noticias` (L317).

**Números:** **0** ganhos; **3** pioras; **0 de 4** tipos de mercado com ganho (`regime_*.csv`).

---

### 14. "O ganho das notícias no compra/venda era um falso positivo" (2 min)

**Fala:** é o melhor exemplo de por que o protocolo importa. Na validação, as notícias pareciam melhorar o compra/venda (+0,030, significativo com Holm, melhor nos 5 anos). Havia um sinal de alerta: com a logística, o efeito ia no sentido oposto. Tratamos como hipótese e testamos em 2025: o ganho sumiu. No walk-forward aninhado, a regra chegou a adotar as notícias em 2024 e 2025, e mesmo assim não superou o modelo sem notícias.

**Gráfico:** cada ponto é o ganho das notícias diárias na acurácia balanceada (LightGBM B − A); o traço é o IC de 95%; a linha tracejada é o zero.
1. Validação 2020–2024: **+0,030** (p Holm < 0,001) → `results/ablation_3classes_delta.csv`.
2. Teste único em 2025: **−0,009** (p = 0,37) → `final_compra_venda_confirmatorio.csv`; `final_model.py`, `test_buy_sell` (L79).
3. Walk-forward aninhado 2021–2025: **−0,005** (p = 0,61) → `nested_3classes_delta.csv`.
- Figura: `presentation_figures.py`, `fig_hipotese` (L373).

**Fala sugerida para "falso positivo":** "um resultado que passou no teste estatístico, mas não se repetiu em dados novos".

---

### 15. "Em 2025, as estratégias ganharam por ficar fora do mercado" (2 min)

**Fala:** para traduzir em dinheiro, simulamos 2025 com custo de 0,15% por operação, sempre comprado ou fora. As ativas ganharam do buy & hold, mas porque ficaram fora num ano de queda (o gráfico da direita mostra os dias comprado). De 2020 a 2025, nenhuma superou o buy & hold.

**Gráficos (nativos do PowerPoint, editáveis):**
- Esquerda: retorno em 2025 após custos: compra/venda A **+7,3%**, compra/venda B **+3,3%**, direção (LightGBM A) **−2,6%**, alvo de volatilidade (HAR-X) **−5,6%**, buy & hold **−7,7%**.
- Direita: % dos dias comprado: 30 / 37 / 54 / 99 / 100.
- Fontes: `results/final_backtest.csv`; `final_model.py`, `run_backtest` (L99); `models.py`, `backtest` (L338, custo de 0,0015 por lado) e `performance` (L352).
- **Alvo de volatilidade**: fica comprado e ajusta o tamanho da posição para a carteira ter 50% de volatilidade anual, usando a previsão do HAR-X → `final_model.py`, `VOL_TARGET` (L43).
- **Sharpe 0,99 contra no máximo 0,91**: buy & hold contra a melhor estratégia de 2020 a 2025 → `notebooks/modeling_baseline.ipynb`.

---

### 16. "Da proposta ao resultado: a pergunta mudou por causa dos dados" (1,5 min)

**Fala:** percorrer a proposta da entrega 1 item por item (tabela). A pergunta mudou por causa dos dados, e isso faz parte do resultado.

**Elementos:**
- Feito: volatilidade, classificador e estudo de eventos.
- Transformado: o sentimento virou a pergunta central; os regimes (ANOVA) viraram a avaliação por tipo de mercado.
- Descartado: rendimento com dados on-chain, porque quebraria a comparação entre os 11 países.
- Não feito: RBM/BAM (redes para padrões extremos), que fica como próximo passo.
- A proposta original está em `MADES/presentations/apresentação1.pptx`.

---

### 17. "Risco previsível, direção não, e notícias contam o passado" (1,5 min)

**Fala:** as três conclusões e para quem cada uma importa. Contribuição de método: o protocolo derrubou um falso positivo que tinha passado nos outros filtros.

**Elementos:** todos os números já apareceram antes: Granger e estudo de eventos (slide 6), comparação com e sem notícias (13), 4 de 5 anos (10), −47% (11), AUC de 0,53 (12).

---

### 18. "Limitações e próximos passos: o ganho é real, mas modesto" (1,5 min)

**Fala:** ler as limitações com transparência e propor os próximos passos (outro projeto).

**Elementos:**
- R² de 0,10, negativo em 2023 (slide 10). AUC de 0,53 (slide 12).
- Lacunas do GDELT: CoinDesk em 2021–22 e Bloomberg em 2019–21. A Reuters também encolhe a partir de 2022 (veja a contagem no slide 4 e `integrated_eda.ipynb`, §3 e §10).
- O teste de 2021 escolhe o modelo com um único ano (2020) → `nested_decisoes.csv`.
- Hiperparâmetros fixos → `models.py`, `_logit`, `_lgbm_clf` e `RIDGE_ALPHA`.
- Próximos passos:
  - modelo horário com o preço do BTC por hora;
  - eventos agendados (FOMC, CPI, ETFs), cujo horário é conhecido antes;
  - prever períodos de estresse.

---

### 19. Obrigado / Perguntas (—)

Abrir para perguntas. Os slides 20 a 22 são de reserva.

---

### 20. Reserva: tabela completa da volatilidade

`results/nested_vol_resumo.csv` e `nested_vol_testes.csv`. Colunas:
- R² vs. média histórica (do treino);
- R² vs. média do último ano;
- QLIKE;
- erro médio em p.p. de volatilidade anualizada (`mae_pp`);
- AUC dentro de cada ano (`auc_mediana`, média dos anos).

Valores de HAR-X C arredondados a partir do CSV: R² recente 0,08 e AUC 0,59. O `apresent_final.md` cita 0,09 e 0,60; a diferença vem só do arredondamento.

### 21. Reserva: notícias por tipo de mercado

`results/regime_vol_testes.csv`, `regime_dir_delta.csv`, `regime_3classes_delta.csv`; `nested_walk_forward.py`, `regime_analysis` (L201).
- Holm sobre 4 regimes × 3 conjuntos (B, C, B+C) = 12 comparações por tarefa e algoritmo.
- Nenhum ganho. As pioras aparecem na volatilidade baixa e na tendência de alta, e há uma piora na direção (C, volatilidade alta).
- A vantagem da direção sobre o acaso é maior na volatilidade alta (+0,047) e na tendência de alta (+0,038) do que nos outros dois regimes (+0,017).

### 22. Reserva: o que a regra escolheu em cada ano

`results/nested_decisoes.csv`; `nested_walk_forward.py`, `nested_selection` (L63); `news_ablation.py`, `decide` (L193).
- Volatilidade e direção: sempre A. Em 2023, a logística teve AUC de validação maior e foi escolhida.
- Compra/venda: B (LightGBM) em 2024 e 2025.
- Processo completo contra o LightGBM A: AUC −0,012 (p = 0,21) e acurácia balanceada −0,005 (p = 0,61).

---

## Perguntas prováveis e respostas curtas

1. **"Por que não um modelo horário de verdade?"** Mudaria o alvo (próxima hora) e o número de amostras. A comparação com e sem notícias deixaria de ser feita nas mesmas condições. Fica como próximo passo, com o preço horário de uma corretora.
2. **"As notícias não ajudam porque o GDELT é ruim?"** É possível que redes sociais tragam algo, e isso está nas limitações. Mas o estudo de eventos mostra que, nos choques fortes, o preço já tinha se movido. É um problema de ordem dos fatos, não só de qualidade do tom.
3. **"Por que Ridge e não LightGBM na volatilidade?"** Na baseline, o LightGBM foi pior que o HAR (DM p < 0,001; decisão 31 do `pipeline3.md`). O HAR é o padrão da literatura, é estável e interpretável. As variáveis são poucas e têm motivação econômica.
4. **"0,10 de R² é pouco?"** É o ganho *além* de uma média recente, que já é uma referência forte. Contra a média histórica, o R² é 0,31, e o ganho é significativo (DM p = 0,035).
5. **"Por que Holm e não Bonferroni?"** Holm controla o mesmo erro (a chance de ao menos um falso positivo) e é menos conservador.
6. **"O backtest prova que a estratégia funciona?"** Não. Um ano só, ganho por ficar fora num ano de queda, e de 2020 a 2025 nenhuma estratégia superou o buy & hold.
7. **"Isso é causalidade?"** Não. Granger e o estudo de eventos medem precedência. O que se conclui é que a notícia não antecipa o preço; não afirmamos que o preço "causa" a notícia.
8. **"Por que τ = 0,30%?"** É o custo de ida e volta (2 × 0,15%). Abaixo disso, operar não compensa.

---

## Como regenerar tudo

Rodar a partir de `MADES/sources/`, com o venv ativo.

```powershell
python -m modeling.news_ablation          # validação 2020–2024 → results/ablation_*.csv
```
```powershell
python -m modeling.final_model            # teste único 2025 e backtest → results/final_*.csv
```
```powershell
python -m modeling.nested_walk_forward    # walk-forward aninhado e regimes → results/nested_*.csv, regime_*.csv
```
```powershell
python -m modeling.presentation_figures --tema teal   # figuras desta apresentação → results/fig_apres3_*.png
```

Sem `--tema teal`, o script gera as figuras na paleta da apresentação 2 (`fig_apres_*.png`).
No Windows, se o print final der erro de encoding, rode antes `$env:PYTHONIOENCODING = "utf-8"`.

---

## Revisão final

**Linha do tempo:** fica explícita no slide 2 e é retomada nos slides 6 ("o que já sabíamos"), 7 ("pergunta da entrega 2") e 16 (proposta × resultado). As etapas novas desta entrega aparecem marcadas como NOVO no slide 5.

**Descobertas, na ordem em que aparecem:**
1. O preço se move antes da notícia (entrega 2, slide 6).
2. O momento da notícia (por hora) não revela um sinal escondido (slides 7 e 13).
3. A volatilidade é previsível, sobretudo na turbulência (slides 10 e 11).
4. A direção quase não é previsível (slide 12).
5. O único "ganho" das notícias era um falso positivo (slide 14).
6. No dinheiro, o ganho veio de ficar fora do mercado (slide 15).

**Conclusões:** o slide 17 traz as três conclusões e para quem importam; o slide 18 traz as limitações e os próximos passos.

**O que conferimos:**
- Todos os números foram checados contra `results/*.csv`.
- "Placebo" e "ablação" não aparecem nos slides; só aparecem em nomes de arquivos e funções citados nas fontes e neste roteiro.
- Os termos técnicos (AUC, QLIKE, walk-forward, regimes) são definidos no próprio slide em que aparecem.

**Pontos de atenção:**
- A data na capa está como "DEZEMBRO DE 2026". Troque pelo dia exato, se quiserem.
- Bebas Neue precisa estar instalada na máquina da apresentação (ou apresentem em PDF).
- O slide 4 diz "5 veículos", mas The Block contribui com 1 notícia só (veja o slide 4 acima). Se preferirem, troquem por "4 veículos principais".
- A reserva R1 tem uma diferença de arredondamento em relação ao `apresent_final.md` (veja o slide 20 acima).

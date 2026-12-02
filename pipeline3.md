# Pipeline 3 — Notícias por hora, comparação A/B/C, modelo final e robustez

### Este documento continua o [pipeline2.md](pipeline2.md). Registra o caminho entre a modelagem baseline (22/10) e o fechamento do projeto: a base horária de notícias, a reorganização do código em scripts independentes, a comparação A/B/C (as notícias agregam desempenho ao modelo?), o modelo final, a verificação de robustez (walk-forward aninhado e análise por regime), as métricas e as conclusões. Para cada decisão: o que foi escolhido, por quê, e o que foi descartado.

**Como ler o diagrama** (mesma legenda dos pipelines 1 e 2)

| Forma / cor | Significado |
|---|---|
| Losango amarelo | ponto de decisão, em que houve dúvida no grupo |
| Retângulo arredondado cinza | etapa executada, artefato gerado ou caminho escolhido |
| Retângulo arredondado com borda tracejada | alternativa descartada, com o motivo do descarte |

---

## Flowchart

```mermaid
flowchart TD

    INI("Ponto de partida (pipeline 2)<br/>GDELT diário REAGE ao preço;<br/>AUC só com notícias ~ 0,50<br/>Pergunta da apresentação: e por hora?")

    %% ============ BASE HORÁRIA ============
    H1{"A média diária esconde<br/>o timing das notícias?"}
    H2("Base horária de notícias<br/>news_hourly.csv: 79.615 horas x 30 colunas<br/>(61% das horas sem notícia)")
    H3{"Como usar a base horária<br/>sem perder a comparabilidade?"}
    H3S("ESCOLHIDO: alvo e modelo DIÁRIOS;<br/>a hora vira feature: tom das últimas 3h/6h<br/>antes das 24h UTC, tendência intradiária,<br/>pior/melhor hora, concentração da atenção")
    H3X("DESCARTADO: modelo em frequência horária<br/>(prever a próxima hora)<br/>Motivo: outro alvo e outro nº de amostras,<br/>não comparável; exige preço horário do BTC<br/>(fica para outro projeto)")

    INI --> H1 --> H2 --> H3
    H3 --> H3S
    H3 -.-> H3X

    %% ============ ORGANIZAÇÃO DO CÓDIGO ============
    O1{"Manter um main.py<br/>para todo o pipeline?"}
    O1S("ESCOLHIDO: um script independente por etapa<br/>coleta, processamento, integração, modelagem<br/>HuggingFace por padrão; fontes originais<br/>(APIs, BigQuery) mantidas como opção")
    O1X("DESCARTADO: main.py único<br/>Motivo: estava incompleto e misturava<br/>etapas; scripts separados facilitam o<br/>entendimento e o controle")
    O2("Convenção da defasagem de publicação<br/>HuggingFace = base SEM defasagem;<br/>defasagem aplicada só em to_point_in_time<br/>Os dois caminhos geram a mesma base (verificado)")

    H3S --> O1
    O1 --> O1S --> O2
    O1 -.-> O1X

    %% ============ COMPARAÇÃO A/B/C ============
    C1{"Como medir se as<br/>notícias agregam?"}
    C1S("ESCOLHIDO: ablação com o mesmo alvo,<br/>validação e algoritmo; só mudam as features<br/>A = sem notícias; B = A + diárias<br/>C = A + horárias; B+C")
    C2{"Como escolher o modelo<br/>sem viciar o teste?"}
    C2S("ESCOLHIDO: validação walk-forward 2020-2024<br/>para escolher; 2025 reservado para o teste final<br/>Regra: notícias só entram se superarem A<br/>com p < 0,05 após correção de Holm")
    C2X("DESCARTADO: escolher e avaliar em 2020-2025<br/>Motivo: o modelo seria escolhido no mesmo<br/>período em que é avaliado (viés de seleção)")

    O2 --> C1 --> C1S --> C2
    C2 --> C2S
    C2 -.-> C2X

    V1("Validação: volatilidade<br/>nenhum conjunto supera A; C PIORA<br/>(DM p Holm = 0,012)")
    V2("Validação: direção<br/>todos os ΔAUC <= 0; nenhum significativo")
    V3("Validação: compra/venda (3 classes)<br/>LightGBM B > A (+0,030, p Holm < 0,001),<br/>nos 5 anos; mas o logit vai no sentido oposto<br/>-> hipótese a confirmar em 2025")

    C2S --> V1
    C2S --> V2
    C2S --> V3

    F1("Teste final 2025 (único uso do ano)<br/>Volatilidade: HAR-X A R² = 0,42, melhor que GARCH<br/>Direção: LightGBM A AUC 0,53 (IC inclui 0,5)<br/>Confirmatório: LightGBM B vs A = -0,009 (p = 0,37)<br/>-> ganho das notícias NÃO confirmado")

    FIM("CONCLUSÃO<br/>Notícias (diárias ou horárias) não agregam<br/>desempenho fora da amostra, em 5 anos e 4 regimes<br/>Volatilidade: previsível com o histórico do BTC,<br/>sobretudo na turbulência<br/>Direção: vantagem pequena (AUC 0,53), ~3x menor")

    V1 --> F1
    V2 --> F1
    V3 --> F1

    R1{"Um único ano de teste basta?<br/>2025 foi atípico (vol. 38% a.a.<br/>contra 56% em 2020-2024)"}
    R1S("ESCOLHIDO: walk-forward aninhado<br/>para cada ano Y de 2021 a 2025, a escolha<br/>é refeita só com 2020..Y-1 e testada em Y<br/>-> 5 testes confirmatórios")
    R1X("DESCARTADO: validação cruzada combinatória<br/>com purga (CPCV)<br/>Motivo: treina com o futuro do período testado;<br/>supõe que o mercado não muda de regime")
    R2("Métricas que não dependem do nível do regime<br/>QLIKE, R² contra a média do último ano,<br/>AUC dentro de cada ano")
    R3("Análise por regime (informação do próprio dia)<br/>vol. alta x baixa; tendência de alta x de queda")
    R4("Robustez: notícias não agregam em nenhum ano<br/>nem em nenhum regime; volatilidade previsível,<br/>mas o ganho real é menor (R² 0,10 vs. média recente)<br/>e se concentra na turbulência")

    F1 --> R1
    R1 --> R1S --> R2 --> R3 --> R4 --> FIM
    R1 -.-> R1X

    %% ============ ESTILOS ============
    classDef decisao fill:#f8e3a6,stroke:#d99400,stroke-width:2px,color:#0b0b0b
    classDef padrao fill:#dbd7cd,stroke:#7c7a74,stroke-width:1.5px,color:#0b0b0b
    classDef descarte fill:#eceae3,stroke:#7c7a74,stroke-width:1.5px,stroke-dasharray:5 4,color:#0b0b0b

    class H1,H3,O1,C1,C2,R1 decisao
    class INI,H2,H3S,O1S,O2,C1S,C2S,V1,V2,V3,F1,R1S,R2,R3,R4,FIM padrao
    class H3X,O1X,C2X,R1X descarte
```

---

## Registro de decisões

Numeração contínua com o [pipeline2.md](pipeline2.md). Os números citados estão nos arquivos de `sources/results/`.

### Base horária e organização do código

| # | Decisão | Justificativa | Descartado | Onde |
|---|---|---|---|---|
| 21 | **Base horária de notícias** (agregação por hora UTC, com somas e contagens, como a diária) | Hipótese levantada na apresentação de 29/10: a média diária pode apagar o *timing* das notícias, e talvez a notícia anteceda o preço em horas. | — | `nlp_processing.py` (`hourly_features`, `run_hour`) |
| 22 | **Alvo e modelo continuam diários**; a base horária vira *features* diárias | Para comparar com e sem notícias, os modelos precisam prever o mesmo alvo, no mesmo período. A linha do dia *t* continua usando só as notícias até as 24h UTC de *t* (sem vazamento). Isso revisita o descarte do intradiário no pipeline 1 (#E2X) sem contrariá-lo: a granularidade do modelo segue diária. | Modelo em frequência horária: outro alvo e outro número de amostras (não comparável) e exigiria coletar o preço horário do BTC. Fica para outro projeto. | `features.py` (`hourly_news_features`) |
| 23 | **10 features horárias**: tom das últimas 3h e 6h, tom tardio menos o do dia, tendência intradiária (2ª metade − 1ª), participação das últimas 6h no volume, pior e melhor hora (≥ 2 notícias), fração de horas com notícia, concentração no pico, horas desde a última notícia | Capturam o que a média diária perde: *quando* as notícias saíram e como o tom mudou ao longo do dia. Três delas são quase independentes das diárias (tom tardio relativo, tendência intradiária e participação das últimas 6h: correlação máxima de 0,08 a 0,11; `results/ablation_corr_horarias_diarias.csv`). Poucas features para limitar o sobreajuste, que já tinha aparecido na baseline. | Features por cluster e por hora: 61% das horas não têm notícia, e os clusters já não mostraram sinal no diário (#13). | `features.py` |
| 24 | **Um script independente por etapa**; `main.py` removido | O `main.py` estava incompleto e misturava etapas. Cada script tem seu ponto de entrada e avisa qual script gera a entrada que falta. | `main.py` único. | `data_collection/`, `data_processing/`, `modeling/` |
| 25 | **HuggingFace por padrão, fontes originais mantidas no código** | Todos usam a mesma versão dos dados, mas a origem (APIs, BigQuery) continua reprodutível: `--local` processa os CSVs originais, e `--push` republica. Há um único dataset de notícias no HuggingFace em uso (`Fugant1/gdelt_mades`); `nlp_collector --download` o separa de volta nos dois CSVs originais (verificado: idênticos byte a byte), o que torna `gdelt_mades1`/`gdelt_mades2` redundantes. A remoção de duplicatas por URL, que tinha se perdido na troca para o HuggingFace, voltou (79.186 notícias únicas). | Apagar o código de coleta. | `data_collector.py`, `nlp_collector.py`, `--local` |
| 26 | **Convenção da defasagem de publicação**: a base no HuggingFace é sempre SEM defasagem, aplicada num único lugar (`to_point_in_time`) | Antes, republicar a base com `--local --push` faria o caminho padrão defasar duas vezes, sem nenhum erro. Agora os dois caminhos geram a mesma `struc_pit_dataframe.csv` (verificado: idêntica à anterior, inclusive nos NaN). | Republicar a base já defasada (exigiria mudar o padrão em sincronia). | `struc_data_processing.py` |

### Comparação A/B/C e modelo final

| # | Decisão | Justificativa | Descartado | Onde |
|---|---|---|---|---|
| 27 | **Ablação A/B/C**: A = sem notícias; B = A + 10 features diárias; C = A + 10 horárias; B+C (sensibilidade) | Mesmo alvo, validação e algoritmo; só mudam as features. B e C têm o mesmo tamanho, então a comparação entre diário e horário é justa. Na direção, A = BTC + mercado/macro (77 features); na volatilidade, A = HAR + `mercado_vol` (o melhor HAR-X da baseline). | Comparar com as 50 features de notícias da baseline: B teria 5 vezes mais colunas que C. | `news_ablation.py` (`feature_sets`) |
| 28 | **Validação 2020–2024; 2025 reservado** para o teste final | Escolher o modelo e avaliá-lo no mesmo período superestima o desempenho (viés de seleção). 2025 só é usado uma vez, depois de fixada a escolha. | Escolher e avaliar em 2020–2025. | `news_ablation.py`, `final_model.py` |
| 29 | **Regra de decisão** definida antes de rodar: notícias só entram se superarem A com p < 0,05 **após correção de Holm** | Há 3 comparações com notícias por tarefa e algoritmo; sem correção, ~1 falso positivo a cada 7 famílias de testes já seria esperado. O ΔAUC é **pareado** (os mesmos dias sorteados nos dois modelos, bootstrap em blocos de 30 dias); a volatilidade usa Diebold-Mariano. | Comparar médias sem teste; IC individual de cada modelo (não mede a diferença entre eles). | `models.py` (`delta_auc`, `delta_metric`, `holm`) |
| 30 | **Compra/venda (3 classes) incluída na regra**, depois de ver a validação e antes de tocar em 2025, como hipótese a confirmar | Na validação, o LightGBM B superou A na acurácia balanceada (+0,030, p Holm < 0,001), em todos os 5 anos e nas 3 classes (não só em "manter"). Mas o logit ia no sentido oposto, e o número de comparações era grande. O jeito correto é um **teste confirmatório único** em 2025. | Aceitar o ganho só com a validação; descartá-lo sem testar. | `news_ablation.py` (`decide`), `final_model.py` |
| 31 | Volatilidade: **só HAR-X (Ridge)**, sem LightGBM | A baseline já mostrou o LightGBM pior que o HAR na volatilidade (DM p < 0,001). | LightGBM na volatilidade. | `news_ablation.py` |
| 32 | **Backtest de 2025 apenas descritivo** | Um ano de um único ativo não permite afirmar superioridade de estratégia. | — | `final_model.py` |

### Robustez: walk-forward aninhado e regimes

| # | Decisão | Justificativa | Descartado | Onde |
|---|---|---|---|---|
| 33 | **Walk-forward aninhado** como avaliação principal: para cada ano Y de 2021 a 2025, a mesma regra de decisão (#29, #30) é aplicada só com 2020..Y-1 e avaliada em Y | Crítica do grupo: um único ano de teste (2025) pode ser atípico e inflar ou abafar os resultados. Foi o que aconteceu: 2025 foi calmo (38% a.a. contra 56%), o que inflou o R². O esquema aninhado dá 5 testes confirmatórios e avalia o **processo** de escolha. As previsões de cada ano só usam o passado, então são calculadas uma vez e só a seleção muda com Y. | CPCV (validação cruzada combinatória com purga): treina com o futuro do período testado e supõe estacionariedade, justamente o que os regimes quebram. Janela móvel no lugar da expansiva: muda o modelo, não a avaliação. | `nested_walk_forward.py` |
| 34 | **Métricas que não dependem do nível do regime**: QLIKE (Patton, 2011), R² contra a média dos últimos 365 dias **já conhecidos** (alvo defasado em 7 dias) e AUC **dentro de cada ano** | O R² contra a média do treino mede em parte "acompanhar o nível do regime", o que uma média recente também faz. A AUC com vários anos juntos é inflada pelas diferenças de nível entre os anos: a própria média recente tem AUC de 0,67 com os anos juntos e de 0,50 dentro de cada ano. | Ficar só com o R² contra a média do treino e com a AUC agregada (corrigido: o "7 vezes mais previsível" virou "3 vezes"). | `models.py` (`qlike`, `recent_benchmark`, `r2_vs`, `dm_test`) |
| 35 | **Regimes definidos com informação do próprio dia**: volatilidade de 30 dias acima/abaixo da sua mediana do último ano; preço acima/abaixo da média móvel de 200 dias | Responde "a conclusão depende do tipo de mercado?" sem usar o futuro para classificar o dia. | Regimes definidos pelo futuro (ex.: a volatilidade realizada do próprio alvo): vazamento. | `nested_walk_forward.py` (`regimes`) |
| 36 | **Holm sobre regimes × conjuntos** (12 comparações por tarefa e algoritmo) | Com 4 regimes e 3 conjuntos, falsos positivos ficam muito prováveis sem correção. | — | `nested_walk_forward.py` |
| 37 | **Diebold-Mariano para perdas quaisquer** (quadrática e QLIKE) | As duas perdas podem discordar (e discordam: o HAR-X ganha do GARCH no erro quadrático e empata na QLIKE). Reportar as duas evita escolher a métrica que favorece o modelo. | Só a perda quadrática. | `models.py` (`dm_test`) |

---

## Resultados

### Validação (walk-forward, 2020–2024)

**Volatilidade dos próximos 7 dias** (HAR-X, R² fora da amostra)

| Modelo | R² | vs. A (Diebold-Mariano, p Holm) |
|---|---|---|
| HAR (referência) | 0,247 | — |
| **A**: HAR + mercado | **0,266** | — |
| B: A + notícias diárias | 0,246 | pior, não significativo (0,26) |
| C: A + notícias horárias | 0,256 | **pior, significativo (0,012)** |
| B+C | 0,244 | pior, não significativo (0,26) |

**Direção do dia seguinte** (AUC; ΔAUC pareado em relação a A)

| Conjunto | logit AUC | ΔAUC (p Holm) | LightGBM AUC | ΔAUC (p Holm) |
|---|---|---|---|---|
| **A** | 0,517 | — | **0,529** | — |
| B | 0,517 | 0,000 (1,00) | 0,526 | −0,004 (0,66) |
| C | 0,513 | −0,004 (0,98) | 0,513 | −0,017 (0,12) |
| B+C | 0,516 | −0,001 (1,00) | 0,517 | −0,012 (0,44) |

**Compra / manter / venda** (τ = 0,30%; acurácia balanceada; acaso = 0,333)

| Conjunto | logit | Δ vs. A (p Holm) | LightGBM | Δ vs. A (p Holm) |
|---|---|---|---|---|
| **A** | 0,372 | — | 0,367 | — |
| B | 0,358 | −0,014 (0,11) | **0,397** | **+0,030 (< 0,001)** |
| C | 0,357 | −0,015 (0,11) | 0,391 | +0,024 (0,036) |
| B+C | 0,353 | −0,019 (0,07) | 0,385 | +0,018 (0,09) |

**Decisão** (`results/ablation_decisao.csv`): volatilidade = HAR-X **A**; direção = LightGBM **A**; compra/venda = LightGBM **B** (a confirmar).

Gráficos: `results/fig_ablation_delta_auc.png` e `results/fig_ablation_vol_r2.png`.

### Teste final (2025, treino até 2024 com embargo de 7 dias)

| Tarefa | Modelo final | Resultado | Referência |
|---|---|---|---|
| Volatilidade | HAR-X A | **R² = 0,42**; erro médio de 13,8 p.p. na volatilidade anualizada | melhor que GARCH (DM p < 0,001) e que a persistência (p = 0,006); igual ao HAR (p = 0,58) |
| Direção | LightGBM A | AUC = 0,53, IC 95% [0,48; 0,59] | o IC inclui 0,5 (moeda) |
| Compra/venda | LightGBM B | acurácia balanceada = 0,376, IC [0,30; 0,43] | o IC inclui 0,333 (acaso) |
| **Confirmatório** | LightGBM B vs. A | **Δ = −0,009, IC [−0,049; 0,017], p = 0,37** | **o ganho das notícias não se repete** |

**Ressalva sobre o R² de 2025:** 2025 foi um ano calmo (volatilidade realizada média de 38% ao ano, contra 56% em 2020–2024). O R² mede o ganho sobre a média do treino, que ficou alta demais para esse ano, e isso infla o número. As métricas de ordenação, menos sensíveis ao nível (`results/*_vol_metricas_extra.csv`), mostram um 2025 **mais difícil** que a validação: AUC "volatilidade acima da mediana" de 0,57 (validação: 0,70) e Spearman de 0,25 (validação: 0,43). Nelas, o GARCH empata com o HAR-X (validação) ou fica levemente à frente (2025: AUC 0,59). A vantagem do HAR-X sobre o GARCH está no **nível** da previsão (erro e R²), não na ordenação.

Em 2025, a comparação A/B/C (só para transparência, sem uso na escolha) mostra o mesmo quadro: na volatilidade, A (R² 0,42) > C (0,39) > B (0,38); na direção e no compra/venda, as diferenças entre conjuntos ficam dentro do ruído.

**Backtest de 2025** (descritivo, custo de 0,15% por unidade negociada; `results/fig_final_backtest.png`)

| Estratégia | Retorno | Vol. anual | Sharpe | Máx. drawdown |
|---|---|---|---|---|
| Buy & hold | −7,7% | 42% | 0,02 | −32% |
| Alvo de volatilidade (HAR-X) | −5,6% | 41% | 0,06 | −32% |
| Direção (LightGBM A) | −2,6% | 32% | 0,07 | −34% |
| Compra/venda (LightGBM B, com notícias) | +3,3% | 28% | 0,26 | −31% |
| Compra/venda (LightGBM A, sem notícias) | **+7,3%** | 27% | 0,40 | −35% |

As estratégias ativas perderam menos que o buy & hold porque ficaram fora do mercado em boa parte de um ano de queda (exposição de 30% a 55%), não porque acertaram a direção: a AUC e a acurácia balanceada de 2025 não se distinguem do acaso. Com um único ano, isso não é evidência de estratégia lucrativa.

### Robustez: walk-forward aninhado (5 anos de teste, 2021–2025) e regimes

Arquivos: `results/nested_*.csv`, `results/regime_*.csv`; gráficos: `fig_nested_por_ano.png` e `fig_regime_delta.png`.

**Decisões do processo aninhado** (`nested_decisoes.csv`):
- volatilidade e direção: **A em todos os anos** (na direção, o logit foi escolhido em 2023);
- compra/venda: A (logit) de 2021 a 2023 e **B (LightGBM) em 2024 e 2025**.

**Volatilidade** (1.819 dias):

| Modelo | R² vs. média do treino | R² vs. média do último ano | QLIKE | AUC dentro de cada ano |
|---|---|---|---|---|
| Média do último ano | 0,23 | 0 | 0,534 | 0,50 |
| GARCH(1,1)-t | 0,15 | −0,10 | 0,438 | 0,61 |
| HAR | 0,30 | 0,09 | 0,463 | 0,60 |
| **HAR-X A** | **0,31** | **0,10** | 0,449 | 0,61 |
| HAR-X B / C / B+C | 0,31 / 0,30 / 0,30 | 0,10 / 0,09 / 0,09 | 0,498 / 0,457 / 0,498 | 0,59 / 0,60 / 0,58 |

**Testes da volatilidade:**
- **HAR-X A contra a média do último ano:** melhor (Diebold-Mariano p = 0,035 no erro quadrático; p = 0,047 na QLIKE), positivo em 4 de 5 anos. Por ano: 2021 +0,45; 2022 +0,11; 2023 −0,15; 2024 +0,16; 2025 +0,03.
- **Contra o GARCH:** melhor no erro quadrático (p < 0,001); empate na QLIKE (p = 0,52).
- **Notícias contra A:** B piora a QLIKE (p Holm = 0,001); C piora o erro quadrático (p Holm = 0,004).

**Direção e compra/venda** (1.825 dias):

| Modelo | AUC (IC 95%) | AUC média dos anos (anos > 0,5) | Acurácia balanceada 3 classes (IC 95%) |
|---|---|---|---|
| LightGBM A | **0,530 (0,506–0,552)** | 0,532 (5 de 5) | 0,382 (0,354–0,409) |
| LightGBM B | 0,535 (0,511–0,558) | 0,532 (5 de 5) | 0,400 (0,370–0,426) |
| LightGBM C | 0,511 (0,488–0,532) | 0,512 (5 de 5) | 0,402 (0,373–0,426) |
| logit A | 0,500 (0,476–0,522) | 0,495 (2 de 5) | 0,369 (0,336–0,396) |
| Processo aninhado | 0,518 (0,493–0,541) | 0,519 (4 de 5) | 0,377 (0,345–0,405) |

**Notícias contra A** (p de Holm):
- **Direção:** LightGBM B +0,005 (0,94); **C −0,019 (0,012, pior)**; logit B +0,008 (0,28).
- **Compra/venda:** LightGBM B +0,019 (0,22) e C +0,020 (0,22); logit B −0,013 e C −0,016 (0,12).
- **Processo contra LightGBM A:** −0,012 na AUC (p = 0,21) e −0,005 na acurácia balanceada (p = 0,61).

**Regimes** (`regime_*.csv`; dias de teste: volatilidade alta 45%, tendência de alta 61%):

| Regime | Vol.: R² do HAR-X vs. média do último ano | QLIKE do HAR-X / da média do último ano | Direção: AUC − 0,5 (LightGBM A) |
|---|---|---|---|
| Volatilidade alta | **0,18** | **0,333** / 0,624 | **+0,047** |
| Volatilidade baixa | 0,05 | 0,544 / **0,462** | +0,017 |
| Tendência de alta | **0,14** | 0,377 / 0,566 | **+0,038** |
| Tendência de queda | 0,05 | 0,563 / **0,485** | +0,017 |

**Notícias nos regimes:** nenhum ganho significativo em nenhum regime, após Holm (12 comparações por tarefa e algoritmo). Perdas significativas:
- direção: C na volatilidade alta (p Holm = 0,048);
- volatilidade (QLIKE): B na volatilidade baixa (0,016) e na tendência de alta (0,003);
- volatilidade (erro quadrático): C na volatilidade baixa (0,015) e na tendência de alta (0,026).

---

## Conclusões

| Pergunta do projeto | Resposta | Evidência |
|---|---|---|
| Dados estruturados → volatilidade | ✅ **Confirmado, com ressalvas** | Nos 5 anos de teste: R² de 0,31 contra a média do treino, mas de **0,10 contra a média do último ano** (significativo, positivo em 4 de 5 anos). O ganho se concentra na **volatilidade alta** (QLIKE quase pela metade); nos períodos calmos, a média recente é tão boa quanto o modelo. Melhor que o GARCH no erro quadrático, empate na QLIKE. |
| Notícias diárias agregam desempenho? | ❌ **Não** | Nenhum ganho significativo em 5 anos nem em 4 regimes; na volatilidade, pioram a QLIKE. O ganho do compra/venda na validação não se confirmou nem em 2025 nem no esquema aninhado. |
| Notícias **por hora** agregam desempenho? | ❌ **Não** | Pioram de forma significativa a direção (ΔAUC −0,019) e a volatilidade (erro quadrático). O *timing* das notícias não traz informação que o mercado ainda não tenha precificado. |
| A direção / o compra-venda é previsível? | ⚠️ **Muito pouco** | LightGBM A: AUC de 0,530 (IC 0,506–0,552), acima de 0,5 em todos os 5 anos. A vantagem é pequena, mas consistente, e maior na volatilidade alta. Dentro de cada ano, a volatilidade é **cerca de 3 vezes** mais previsível (AUC 0,61 contra 0,53). |

Isso fecha a história iniciada no pipeline 2: o sentimento do GDELT **reage** ao preço (Granger, estudo de eventos), e essa conclusão se mantém fora da amostra, em 5 anos de teste, em 4 regimes e nas granularidades diária e horária. O modelo recomendado é **sem notícias**: HAR-X para a volatilidade (a parte previsível do problema, sobretudo na turbulência), e o classificador de direção/compra-venda como resultado negativo documentado (a vantagem existe, mas é pequena demais para pagar os custos de operar todo dia).

**Lições metodológicas:**
1. **O caso do compra/venda:** na validação, o ganho das notícias parecia robusto (significativo após Holm, presente em todos os anos). No teste confirmatório de 2025, desapareceu, e o esquema aninhado confirmou que a escolha das notícias não melhora o processo.
2. **Um único ano de teste é frágil:** 2025 inflou o R² (0,42 contra a média do treino, mas 0,03 contra a média do último ano).
3. **Métricas que misturam regimes enganam:** a AUC com todos os anos juntos superestimava a previsibilidade da volatilidade ("7 vezes" em vez de "3 vezes"). As métricas que não dependem do nível (QLIKE, R² contra a média recente, AUC dentro de cada ano) devem acompanhar o R².

## Limitações

- **Teste final de 2025:** um único ano, com intervalos de confiança largos (AUC de 0,48 a 0,59). Isso foi tratado com o walk-forward aninhado (5 anos de teste); a limitação que resta é que o teste de 2021 escolhe o modelo com um único ano de validação (2020).
- **Regimes:** o bootstrap em blocos é aplicado sobre os dias de cada regime, que não são todos consecutivos (aproximação).
- **Cobertura do GDELT:** cinco veículos, com lacunas por fonte (CoinDesk em 2021–2022, Bloomberg em 2019–2021). O `EventTimestamp` é o momento em que o GDELT processou a notícia, um pouco depois da publicação: isso evita vazamento, mas pode atrasar o sinal em minutos.
- **Hiperparâmetros fixos** (os da baseline), sem otimização, para não vazar informação do teste; um ajuste fino poderia mudar os números marginalmente, mas não a conclusão.
- **Backtest** sem impostos, sem financiamento e com custo fixo.

## Próximos passos (outro projeto)

1. **Modelo em frequência horária** (prever a próxima hora com e sem notícias), com o preço horário do BTC por uma API de exchange (o yfinance só fornece ~2 anos de candles horários).
2. **Eventos agendados** (FOMC, divulgação do CPI, decisões sobre ETFs): o horário é conhecido de antemão, então não há causalidade reversa.
3. **Prever regimes de estresse / dias extremos** sobre a volatilidade, que se mostrou previsível (retomando a ideia original de "padrões extremos").

---

## Como reproduzir

Cada etapa é um script independente, que lê e grava em `sources/data/` (os resultados da modelagem vão para `sources/results/`). O caminho padrão usa as bases publicadas no HuggingFace; o código que gera essas bases a partir das fontes originais continua disponível (opções marcadas como "fontes originais"). Rode a partir de `MADES/sources`:

```bash
cd MADES/sources

# 1. Dados estruturados -> struc_pit_dataframe.csv
python -m data_processing.struc_data_processing                 # padrão: HuggingFace + defasagem de publicação
#    Fontes originais (exige FRED_API_KEY):
#    python -m data_collection.data_collector                   # coleta FRED, yfinance, BoE, BCB, BoC, StatCan
#    python -m data_processing.struc_data_processing --local    # unifica e limpa (--push publica no HuggingFace)

# 2. Notícias do GDELT -> news_daily.csv, news_hourly.csv, news_clusters.csv
python -m data_processing.nlp_processing                        # padrão: HuggingFace (Fugant1/gdelt_mades)
#    Fontes originais (BigQuery, exige GOOGLE_APPLICATION_CREDENTIALS):
#    python -m data_collection.nlp_collector --execute          # baixa as duas coletas (sem --execute, só estima o custo)
#    python -m data_collection.nlp_collector --push             # publica as coletas no HuggingFace
#    python -m data_collection.nlp_collector --download         # ou: recria os CSVs originais a partir do HuggingFace
#    python -m data_processing.nlp_processing --local           # processa os CSVs originais

# 3. Integração das duas trilhas -> integrated_dataframe.csv
python -m data_processing.integration

# 4. Comparação A/B/C na validação (2020-2024) -> results/ablation_*.csv, decisão do modelo
python -m modeling.news_ablation

# 5. Modelo final: treino até 2024, teste em 2025 -> results/final_*.csv
python -m modeling.final_model

# 6. Robustez: walk-forward aninhado (2021-2025) e regimes -> results/nested_*.csv, results/regime_*.csv (~5 min)
python -m modeling.nested_walk_forward
```

A análise exploratória e a baseline estão em `notebooks/news_processing.ipynb`, `notebooks/integrated_eda.ipynb` e `notebooks/modeling_baseline.ipynb`. Os resultados são determinísticos (sementes fixas): rodar os scripts de novo gera os mesmos números.

# MADES — Guia da apresentação final (apresentação 3)

> Guia para montar a apresentação final (`MADES/presentations/apresentação3.pptx`), em formato de pitch. Reúne os resultados do pipeline 3 (comparação A/B/C, modelo final, walk-forward aninhado e análise por regime), as métricas e as conclusões do projeto.
>
> **Como usar:**
> - As **seções 1 a 16** são o material de referência: resultados, métricas, conclusões e respostas para a banca.
> - A **seção 17** é o roteiro: **15 slides**, com o que colocar em cada um (mensagem, conteúdo, visual e fala), mais 2 slides de reserva para as perguntas.
> - Para manter a identidade visual, use o mesmo estilo das apresentações 1 e 2 (`MADES/presentations/`).
>
> **Todos os números são reproduzíveis.** Eles vêm de `MADES/sources/results/`, gerados por três scripts (rodar a partir de `MADES/sources`):
> - `python -m modeling.news_ablation`: arquivos `ablation_*` (validação 2020–2024)
> - `python -m modeling.final_model`: arquivos `final_*` (teste único em 2025)
> - `python -m modeling.nested_walk_forward`: arquivos `nested_*` e `regime_*` (5 anos de teste, 2021–2025, e regimes)
> - `python -m modeling.presentation_figures`: figuras `fig_apres_*` dos slides (rodar depois dos três anteriores; lê os CSVs e refaz o estudo de eventos do `integrated_eda.ipynb`)
>
> Os números do estudo de eventos e da baseline vêm dos notebooks `integrated_eda.ipynb` e `modeling_baseline.ipynb` (ver [pipeline2.md](pipeline2.md)). Cada seção indica, entre parênteses, os arquivos de origem.

---

## 1. A mensagem em uma frase

**Notícias não preveem o Bitcoin: elas reagem a ele. O que dá para prever é o risco (a volatilidade), principalmente nos períodos turbulentos, e não a direção. Provamos isso com um protocolo que testa cada afirmação em 5 anos fora da amostra e em diferentes regimes de mercado.**

---

## 2. O problema (o gancho)

- O mercado de cripto é movido por narrativas: "notícia boa sobe, notícia ruim cai". Existem produtos inteiros vendidos com base em *sentiment analysis* de notícias e redes sociais.
- A pergunta que quase ninguém testa direito: **a notícia chega antes do preço ou depois dele?** Se chega depois, o sentimento é só um termômetro, não um sinal de compra.
- Os estudos de "sentimento prevê preço" costumam ter quatro falhas:
  - **vazamento de informação** (usar um dado antes de ele ser público);
  - **escolher o modelo no mesmo período em que ele é avaliado**;
  - **muitas comparações sem correção** (algum resultado acaba "significativo" por acaso);
  - **concluir a partir de um único período de teste**, que pode ser atípico.

## 3. A nossa proposta: MADES (Market Analysis Driven by Event Studies)

Cruzar o Bitcoin com **duas fontes heterogêneas** e testar, com rigor, o que cada uma acrescenta:

| Trilha | Fonte | Escala |
|---|---|---|
| Estruturada | Mercado e macroeconomia de **11 países** (G8 + BRICS, sem a Rússia): bolsas, câmbio, juros e inflação (FRED, yfinance, BoE, BCB, BoC, StatCan) | **43 séries**, 3.650 dias (2016–2025) |
| Não estruturada | Notícias do **GDELT** (Bloomberg, Reuters, CoinDesk, Cointelegraph, The Block), com tom, temas e organizações | **79.186 notícias** (2017–2026), 11 temas por clusterização |

**Pergunta central:** *depois de tudo que o mercado já mostra, as notícias acrescentam poder preditivo?* Testamos isso em duas resoluções de tempo: por **dia** e por **hora**.

---

## 4. O pipeline em 6 passos

1. **Coleta** das duas trilhas, publicada no HuggingFace (todos usam a mesma versão; o código de coleta original continua no repositório).
2. **Auditoria anti-vazamento:** o CPI de janeiro aparecia na base em 01/01, mas só é divulgado por volta de 15/02. Corrigimos com a **defasagem de publicação** de cada série (CPI dos EUA: 45 dias; demais CPIs: 55).
3. **Notícias:** tom ajustado pela fonte (cada veículo tem um "tom de base" diferente), 11 temas escolhidos por estabilidade (bootstrap), agregação por **dia** e por **hora** UTC.
4. **EDA e estudo de eventos:** quem vem primeiro, a notícia ou o preço?
5. **Modelagem:** comparação A/B/C (com e sem notícias), com testes pareados e correção para múltiplas comparações.
6. **Robustez:** walk-forward aninhado (5 anos de teste, cada um com a escolha do modelo refeita só com o passado) e análise por **regime de mercado**.

---

## 5. Primeiro achado: a notícia reage ao preço (EDA, pipeline 2)

| Evidência | Resultado |
|---|---|
| Causalidade de Granger | Retorno do BTC → tom das notícias: **p < 0,001**. Tom → retorno: **não significativo** |
| Estudo de eventos (choques de tom > 2σ) | O BTC acumula **+4% nos 5 dias ANTES** dos choques positivos (placebo com 1.000 sorteios: p = 0,004) e **nada depois** |
| Por tema (11 clusters, 22 testes com correção de Holm) | **Nenhum tema** antecipa o preço |

> Mensagem do slide: "as notícias contam o que já aconteceu".

---

## 6. O desenho do teste

**A comparação A/B/C.** Mesmo alvo, mesma validação e mesmos algoritmos (regressão logística e LightGBM); **só mudam as features**:

| Base | Features | Nº |
|---|---|---|
| **A** (sem notícias) | BTC (retornos, volatilidade, volume, RSI, Bollinger...) + mercado/macro dos 11 países | 77 |
| **B** (notícias diárias) | A + tom, volume e dispersão das notícias do dia (1, 3, 7 dias) | 87 |
| **C** (notícias por hora) | A + o *timing*: tom das últimas 3h e 6h antes do fechamento, tendência ao longo do dia, pior e melhor hora, concentração da atenção | 87 |
| B+C | as duas | 97 |

Essas contagens valem para a direção e para o compra/manter/venda. Na **volatilidade**, o modelo é o HAR (o histórico de volatilidade do BTC) mais um conjunto menor de variáveis: A = 6 de mercado; B e C = 16 (mais 10 de notícias cada); B+C = 26.

**Três tarefas:**
- **volatilidade** dos próximos 7 dias;
- **direção** do dia seguinte (alta/baixa);
- **compra / manter / venda**, com limiar τ = 0,30%, o custo de ida e volta (taxa + slippage). É o objetivo original do projeto.

**Regra de decisão** (fixada antes de rodar): as notícias só entram no modelo se superarem A com **p < 0,05 após a correção de Holm**, usando testes **pareados** (os mesmos dias nos dois modelos, bootstrap em blocos de 30 dias; Diebold-Mariano na volatilidade).

**Dois esquemas de avaliação** (o segundo responde à crítica de que um único ano de teste pode ser atípico):

| Esquema | Como funciona | Anos de teste |
|---|---|---|
| Hold-out | escolhe o modelo em 2020–2024, testa uma vez em 2025 | 1 |
| **Walk-forward aninhado** (principal) | para cada ano Y, refaz a escolha **só com os anos anteriores** a Y e testa em Y | **5** (2021–2025) |

Nos dois, cada ano é previsto só com dados anteriores a ele (walk-forward com embargo de 7 dias). O aninhado avalia o **processo de escolha**, não um modelo específico, e mostra se o resultado se repete entre anos muito diferentes: a volatilidade média foi de 75% ao ano em 2021 e de 38% em 2025.

**Análise por regime:** os dias de teste foram classificados com informação disponível no próprio dia:
- **volatilidade alta** (45% dos dias) × **baixa** (55%): volatilidade de 30 dias acima ou abaixo da sua mediana do último ano;
- **tendência de alta** (61%) × **de queda** (39%): preço acima ou abaixo da média móvel de 200 dias.

---

## 7. Resultado 1: a volatilidade é previsível, principalmente na turbulência

*(Fontes: `nested_vol_resumo.csv`, `nested_vol_testes.csv`, `nested_por_ano.csv`, `regime_vol.csv`)*

Alvo: volatilidade realizada dos **próximos 7 dias**. Modelo: **HAR-X** (HAR, o padrão da literatura, mais 6 variáveis de mercado). Avaliação: walk-forward aninhado, 2021–2025 (1.819 dias).

| Modelo | R² vs. média histórica | R² vs. média do último ano | QLIKE (↓ melhor) | Erro médio (p.p. a.a.) | AUC dentro de cada ano |
|---|---|---|---|---|---|
| Média do último ano (referência que acompanha o regime) | 0,23 | 0 | 0,534 | 19,0 | 0,50 |
| Persistência (repetir a última semana) | −0,02 | −0,32 | 0,979 | 21,9 | 0,59 |
| GARCH(1,1)-t (clássico) | 0,15 | −0,10 | **0,438** | 20,5 | 0,61 |
| HAR | 0,30 | 0,09 | 0,463 | 18,0 | 0,60 |
| **HAR-X A (modelo final)** | **0,31** | **0,10** | 0,449 | **17,8** | **0,61** |

**Como ler (e o que a banca pode perguntar):**
- **Contra a média histórica, o R² é de 0,31. Contra a média do último ano, é de 0,10.** Boa parte do R² "bonito" vem de acompanhar o **nível** do regime, o que uma média recente também faz. O ganho real do modelo sobre essa referência é menor, mas é **significativo** (Diebold-Mariano p = 0,035 no erro quadrático; p = 0,047 na QLIKE) e positivo em **4 de 5 anos** (a exceção é 2023).
- **Ano a ano** (R² contra a média do último ano): 2021: +0,45; 2022: +0,11; 2023: −0,15; 2024: +0,16; 2025: +0,02.
- **Contra o GARCH:** o HAR-X erra significativamente menos no erro quadrático (p < 0,001) e empata na QLIKE (p = 0,52), a perda padrão da literatura de volatilidade. Mensagem justa: "o HAR-X é tão bom ou melhor que o GARCH, e muito mais simples de interpretar".
- **O que mais importa:** o histórico do próprio BTC. Mercado e macro acrescentam pouco em relação ao HAR puro (p = 0,37).

**Onde a previsibilidade está (regimes):**

| Regime | R² vs. média do último ano | QLIKE do HAR-X | QLIKE da média do último ano |
|---|---|---|---|
| **Volatilidade alta** | **0,18** | **0,333** | 0,624 |
| Volatilidade baixa | 0,05 | 0,544 | **0,462** |
| **Tendência de alta** | **0,14** | 0,377 | 0,566 |
| Tendência de queda | 0,05 | 0,563 | **0,485** |

> **O modelo é útil justamente quando o risco importa:** nos períodos turbulentos, ele reduz a perda QLIKE quase pela metade em relação à média recente. Nos períodos calmos, uma simples média do último ano é tão boa quanto ele, ou melhor.

---

## 8. Resultado 2: a direção é quase imprevisível

*(Fontes: `nested_dir_resumo.csv`, `nested_3classes_resumo.csv`, `nested_por_ano.csv`, `regime_dir_delta.csv`)*

Walk-forward aninhado, 2021–2025 (1.825 dias):

| Tarefa | Modelo de referência (LightGBM A, sem notícias) | IC 95% | Acaso |
|---|---|---|---|
| Direção (alta/baixa): AUC | **0,530** | 0,506 a 0,552 | 0,50 |
| Compra/manter/venda: acurácia balanceada | **0,382** | 0,354 a 0,409 | 0,333 |

- **Por que o LightGBM A, e não o "melhor" número da tabela:** algumas variantes com notícias têm números um pouco maiores (LightGBM B: AUC de 0,535; LightGBM C no compra/venda: 0,402), mas a diferença para A não é significativa (seção 10). O A é a referência fixada pela regra de decisão.
- **O processo aninhado completo** (que refaz a escolha a cada ano e, em 2023, escolheu a regressão logística) chega a uma AUC de 0,518 (IC 95%: 0,493 a 0,541), acima de 0,5 em 4 dos 5 anos. No compra/venda, a acurácia balanceada é 0,377.
- **AUC por ano:** 2021: 0,55; 2022: 0,50; 2023: 0,55; 2024: 0,52; 2025: 0,53. Fica acima de 0,5 em **todos os 5 anos**: uma vantagem **pequena, mas consistente**.
- A regressão logística não passa do acaso (AUC 0,500).
- **Por regime**, a vantagem sobre o acaso (AUC − 0,5) é maior na volatilidade alta (+0,047) e na tendência de alta (+0,038) que na volatilidade baixa e na tendência de queda (+0,017 cada).

## 9. Volatilidade × direção: quanto o desempenho cai

*(Fontes: `nested_vol_resumo.csv`, coluna `auc_mediana_media_dos_anos`, e `nested_dir_resumo.csv`, coluna `auc_media_dos_anos`)*

Usando a **mesma métrica** (AUC), **dentro de cada ano** (para não misturar anos de níveis diferentes), e medindo o ganho sobre o acaso (AUC − 0,5):

| Tarefa | AUC média dos 5 anos | Ganho sobre o acaso |
|---|---|---|
| Prever o **risco** (a semana terá volatilidade acima da mediana do ano?) | 0,61 | **+0,11** |
| Prever a **direção** (o preço sobe amanhã?) | 0,53 | **+0,03** |

**A volatilidade é cerca de 3 vezes mais previsível que a direção.** Quando o alvo passa de "quanto vai mexer" para "para que lado vai", a maior parte do poder preditivo desaparece. Isso é coerente com a teoria de mercados eficientes: a direção já está no preço, mas o risco tem memória (períodos agitados vêm em sequência).

> **Nota para o grupo (não vai para o slide):** uma versão anterior deste arquivo dizia "7 vezes", usando a AUC de 2020–2024 calculada com todos os anos juntos (0,70). Essa AUC fica inflada pelas diferenças de nível entre os anos: a própria média do último ano chega a 0,67 com os anos juntos e cai para 0,50 dentro de cada ano. O número correto é 3 vezes.

---

## 10. Resultado 3: as notícias não agregam (em nenhum ano, em nenhum regime)

*(Fontes: `nested_vol_testes.csv`, `nested_dir_delta.csv`, `nested_3classes_delta.csv`, `regime_*.csv`; validação: `ablation_*.csv`)*

**Walk-forward aninhado, 2021–2025** (diferença em relação a A; p após a correção de Holm):

| Tarefa | B (notícias diárias) | C (notícias por hora) |
|---|---|---|
| Volatilidade, QLIKE | **pior** (p Holm = 0,001) | pior, no limite (p Holm = 0,06) |
| Volatilidade, erro quadrático | igual (p Holm = 0,72) | **pior** (p Holm = 0,004) |
| Direção, ΔAUC (LightGBM) | +0,005 (p Holm = 0,94) | **−0,019 (pior, p Holm = 0,012)** |
| Direção, ΔAUC (logit) | +0,008 (p Holm = 0,28) | −0,002 (p Holm = 0,78) |
| Compra/venda, Δ acurácia balanceada (LightGBM) | +0,019 (p Holm = 0,22) | +0,020 (p Holm = 0,22) |
| Compra/venda (logit) | −0,013 (p Holm = 0,12) | −0,016 (p Holm = 0,12) |

**Por regime** (4 regimes × 3 conjuntos, com Holm): **nenhum ganho significativo das notícias em nenhum regime**. Já as perdas significativas aparecem em vários casos:
- direção: as notícias horárias pioram o LightGBM na volatilidade alta (p Holm = 0,048);
- volatilidade (QLIKE): as notícias diárias pioram o modelo na volatilidade baixa (p Holm = 0,016) e na tendência de alta (p Holm = 0,003);
- volatilidade (erro quadrático): as horárias pioram na volatilidade baixa (p Holm = 0,015) e na tendência de alta (p Holm = 0,026).

> **Dado horário:** quebrar as notícias por hora (o *timing*) não revelou um sinal escondido. Ao contrário: as features horárias são as que mais pioram o modelo, tanto na direção quanto na volatilidade.

---

## 11. O momento "quase": a hipótese que caiu (duas vezes)

*(Fontes: `ablation_3classes_delta.csv`, `ablation_3classes_diagnostico.csv`, `final_compra_venda_confirmatorio.csv`, `nested_decisoes.csv`, `nested_3classes_delta.csv`)*

Este é o melhor exemplo de por que o protocolo importa.

- **Na validação (2020–2024)**, o LightGBM de compra/venda **com notícias diárias** parecia melhor que o mesmo modelo sem elas:
  - +0,030 de acurácia balanceada, significativo mesmo após a correção de Holm (p < 0,001);
  - melhor em **todos os 5 anos**;
  - acerto maior em "compra" (de 0,35 para 0,42) e em "manter" (de 0,44 para 0,47), não só na classe majoritária; em "venda", praticamente igual (de 0,31 para 0,30);
  - acerto de direção nos dias com movimento: de 52,1% para 55,3%.
- **Sinal de alerta:** com a regressão logística, o efeito ia no sentido oposto.
- **Teste único em 2025:** Δ = **−0,009** (IC 95%: −0,049 a +0,017; p = 0,37). **O ganho desapareceu.**
- **No walk-forward aninhado**, a regra escolheu as notícias para o compra/venda em 2024 e em 2025 (nos anos anteriores, escolheu A). Mesmo assim, o processo de escolha como um todo **não superou** o modelo sem notícias: Δ = −0,005, p = 0,61. Nos 5 anos juntos, o ganho do LightGBM B (+0,019) não é significativo (p Holm = 0,22).

> Sem os testes fora da amostra, teríamos apresentado "as notícias melhoram o modelo de compra e venda". É exatamente o tipo de falso positivo que torna a literatura de sentimento pouco confiável.

---

## 12. E no dinheiro? (backtest de 2025, descritivo)

*(Fonte: `final_backtest.csv`; o backtest de 2020–2025 vem de `modeling_baseline.ipynb`)*

Custo de 0,15% por operação; estratégias *long/flat* (comprado ou fora, sem venda a descoberto).

| Estratégia | Retorno 2025 | Vol. anual | Sharpe | Máx. drawdown | Tempo no mercado |
|---|---|---|---|---|---|
| Buy & hold | −7,7% | 42% | 0,02 | −32% | 100% |
| Alvo de volatilidade (HAR-X) | −5,6% | 41% | 0,06 | −32% | 99% |
| Direção (LightGBM A) | −2,6% | 32% | 0,07 | −34% | 54% |
| Compra/venda **com** notícias (LightGBM B) | +3,3% | 28% | 0,26 | −31% | 37% |
| Compra/venda **sem** notícias (LightGBM A) | **+7,3%** | 27% | 0,40 | −35% | 30% |

- **Leitura honesta:** as estratégias ativas perderam menos porque ficaram **fora do mercado** num ano de queda, não porque acertaram a direção. Um ano só não prova estratégia lucrativa.
- **Coerência com o resto:** mesmo no backtest, a versão **sem notícias** foi melhor.
- **Na baseline (2020–2025),** nenhuma estratégia superou o buy & hold (Sharpe 0,99 contra ≤ 0,91), e as de direção perdiam dinheiro depois dos custos: cerca de 125 trocas de posição por ano.

---

## 13. Onde está a nossa contribuição

1. **Um resultado negativo confiável, que é raro e útil.** O sentimento de notícias do GDELT **reage** ao Bitcoin em vez de antecipá-lo. Mostramos isso com:
   - Granger e estudo de eventos;
   - ablação fora da amostra em **5 anos de teste**;
   - **4 regimes de mercado**;
   - duas resoluções de tempo (**dia e hora**).

   Em nenhum desses recortes as notícias melhoram o modelo.
2. **Um protocolo à prova de autoengano**, reaproveitável em outros ativos e fontes:
   - defasagem de publicação contra o vazamento de dados macro;
   - tom ajustado pela fonte (sem isso, o "sentimento" mede *quem* publicou, não *o que* foi dito);
   - walk-forward com embargo;
   - ablação com testes **pareados** e correção de Holm;
   - **walk-forward aninhado** (a escolha do modelo é refeita a cada ano, só com o passado);
   - **métricas que não dependem do nível do regime** (QLIKE, R² contra a média recente, AUC dentro de cada ano).

   Esse protocolo derrubou um falso positivo que tinha passado em todos os outros filtros, e corrigiu uma métrica nossa que estava inflada (seção 9).
3. **Para onde olhar:** o valor está no **risco**, não na direção, e principalmente **nos períodos turbulentos**. Nessas fases, um modelo simples e interpretável (HAR-X) reduz o erro de previsão de risco quase pela metade em relação a uma média recente. É quando dimensionar posições e controlar o risco mais importa.
4. **Dados heterogêneos de verdade**: 11 países, 43 séries macro e de mercado, 79 mil notícias, com frequências mensal, diária e horária alinhadas sem vazamento. É o desafio central da disciplina, resolvido de forma reprodutível (scripts independentes, dados no HuggingFace, sementes fixas).

**Para quem isso importa:**
- Para quem **investe**: não pague por sinais de sentimento como preditores de direção; use-os, no máximo, como termômetro.
- Para quem **gerencia risco**: a volatilidade é previsível com dados públicos e modelos simples, sobretudo quando o mercado está agitado.
- Para quem **pesquisa**: um modelo de protocolo para testar "X prevê o preço?" sem cair em vazamento, em múltiplas comparações ou num único período de teste.

---

## 14. Da proposta ao resultado: como a pergunta evoluiu

*(Fontes: `README.md` (proposta inicial), `MADES/notes/relatorio.md`, `pipeline1.md`, `pipeline2.md`, `pipeline3.md`)*

A banca conhece a proposta inicial. Vale mostrar que a pergunta mudou **por causa dos dados**, e que isso é parte do resultado de um projeto investigativo, não um desvio.

| Proposta inicial | O que aconteceu | Por quê |
|---|---|---|
| Prever a **volatilidade** do BTC | ✅ Feito: HAR-X, previsível sobretudo na turbulência | Foi o alvo que se mostrou previsível; virou o centro do resultado |
| Prever o **rendimento (yield/APY)** com dados on-chain | Descartado na coleta | Dados on-chain e APY quebrariam a simetria entre os 11 países (`pipeline1.md`); o foco passou a ser o preço |
| **Classificador de compra e venda** (decisão de 13/08) | ✅ Feito, com resultado negativo | Acerto de 0,38 contra 0,33 do acaso: a direção é quase imprevisível |
| **Sentimento** de notícias como sinal | Virou a pergunta central: a notícia **antecipa ou reage**? | O estudo de eventos mostrou o BTC subindo *antes* dos choques de tom: a notícia reage |
| **Estudo de eventos** | ✅ Feito com choques de tom (+ placebo) | Eventos agendados (FOMC, CPI) ficam como próximo passo, por eliminarem a causalidade reversa |
| **Regimes econômicos** (ANOVA) | Virou a análise por **regime de mercado** na avaliação dos modelos | Mais útil para a pergunta final: "a conclusão muda conforme o mercado?" (não muda) |
| Redes **RBM/BAM** para "padrões extremos" | Não feito | O passo anterior era saber *se* há algo previsível. A resposta (a volatilidade, justamente na turbulência) é a base natural para retomar essa ideia |

**Em uma frase para o slide:** começamos perguntando *"conseguimos prever o Bitcoin com macro e notícias?"* e terminamos respondendo *"o que é previsível (o risco, não a direção) e o que as notícias realmente carregam (o passado, não o futuro)"*.

---

## 15. Limitações (para antecipar as perguntas da banca)

- **O ganho de volatilidade é modesto contra referências fortes:** R² de 0,10 contra a média do último ano, negativo em 2023. Nos períodos calmos, a média recente é tão boa quanto o modelo.
- **A vantagem na direção é pequena** (AUC de 0,53): estatisticamente consistente nos 5 anos, mas não paga os custos de operar todo dia.
- **O primeiro ano do esquema aninhado** (teste em 2021) escolhe o modelo com um único ano de validação (2020).
- **Análise por regime:** o bootstrap em blocos é aplicado sobre os dias de cada regime, que não são todos consecutivos. É uma aproximação.
- **GDELT:** só 5 veículos, com lacunas por fonte (CoinDesk em 2021–2022, Bloomberg em 2019–2021). Não inclui redes sociais (X/Twitter, Reddit), onde o varejo cripto conversa.
- **Hiperparâmetros fixos** (sem otimização), para não vazar informação do teste.
- **Backtest** com custo fixo, sem impostos nem financiamento.

## 16. Próximos passos (outro projeto)

1. **Modelo em frequência horária** (prever a próxima hora), com o preço horário do BTC vindo de uma exchange.
2. **Eventos agendados** (FOMC, divulgação do CPI, decisões sobre ETFs): como o horário é conhecido de antemão, não há causalidade reversa.
3. **Prever regimes de estresse**, construindo sobre a volatilidade, que se mostrou previsível justamente na turbulência.

---

## 17. Roteiro slide a slide (15 slides + 2 de reserva)

**Arco da narrativa:** gancho (1–2) → o que fizemos (3–4) → primeira pista: a notícia reage (5) → como testamos (6–7) → o que é previsível (8–10) → o papel das notícias (11–12) → no dinheiro (13) → fechamento (14–15).

**Regras para todos os slides:**
- **Uma mensagem por slide**, escrita como título-frase (ex.: "A volatilidade é previsível", e não "Resultados de volatilidade").
- **Números arredondados no slide** (2 casas na AUC e no R², 3 na QLIKE); o detalhe fica nas seções 7 a 12, para as perguntas.
- **Não use** a AUC de volatilidade calculada com todos os anos juntos (0,70–0,74), nem "7 vezes" (ver a nota da seção 9).
- **Todas as figuras estão prontas** em `MADES/sources/results/`. As `fig_apres_NN_*.png` foram feitas para os slides: um painel só, letra grande e formato largo; o `NN` é o número do slide. Os slides sem figura (1–4, 6, 14 e 15) usam diagramas, ícones e números montados no próprio PowerPoint.

| Slide | Figura | O que mostra |
|---|---|---|
| 5 | `fig_apres_05_eventos.png` | retorno acumulado do BTC em torno dos choques de tom: +4,3% antes dos positivos, nada depois |
| 7 | `fig_apres_07_walk_forward.png` | esquema do walk-forward aninhado, com a volatilidade de cada ano de teste |
| 8 | `fig_apres_08_vol_por_ano.png` | R² da volatilidade contra a média do último ano, por ano: HAR-X × GARCH |
| 9 | `fig_apres_09_regime_qlike.png` | QLIKE por regime: HAR-X × média do último ano (−47% na volatilidade alta) |
| 10 | `fig_apres_10_vol_vs_direcao.png` | ganho sobre o acaso: risco (+0,11) × direção (+0,03), com os 5 anos |
| 11 | `fig_apres_11_noticias.png` | matriz notícias × A em cada tarefa: "pior" ou "igual", nenhum "melhor" |
| 11 (opcional) | `fig_regime_delta.png` | o mesmo, por regime de mercado (já existia) |
| 12 | `fig_apres_12_hipotese.png` | o ganho das notícias no compra/venda: validação → 2025 → 5 anos |
| 13 | `fig_final_backtest.png` | patrimônio em 2025 por estratégia (já existia) |

### Slide 1 — Título
- **Título:** "MADES: o que realmente dá para prever no Bitcoin?"
- **Subtítulo:** *Market Analysis Driven by Event Studies*: volatilidade, direção e o papel das notícias.
- **Conteúdo:** nomes dos integrantes, disciplina e data, como nas apresentações 1 e 2.
- **Visual:** a mesma identidade visual das apresentações anteriores.

### Slide 2 — O problema: a notícia vem antes ou depois do preço?
- **Mensagem:** todo mundo diz que "notícia boa sobe, notícia ruim cai", mas quase ninguém testa se a notícia **chega antes** do preço.
- **Conteúdo:**
  - existem produtos vendidos com base em *sentiment analysis* de notícias e redes sociais;
  - se a notícia chega depois do preço, ela é um termômetro, não um sinal de compra;
  - as quatro falhas comuns dos estudos: vazamento de informação, escolher o modelo no período de teste, muitas comparações sem correção, um único período de teste.
- **Visual:** 4 ícones, um por falha. Cada falha volta, depois, como uma proteção do nosso protocolo.
- **Fonte:** seção 2.

### Slide 3 — A proposta: duas fontes heterogêneas, uma pergunta
- **Mensagem:** *depois de tudo que o mercado já mostra, as notícias acrescentam poder preditivo?*
- **Conteúdo:**
  - estruturada: **11 países** (G8 + BRICS, sem a Rússia), **43 séries** de bolsas, câmbio, juros e inflação, **3.650 dias** (2016–2025);
  - não estruturada: **79.186 notícias** do GDELT (Bloomberg, Reuters, CoinDesk, Cointelegraph, The Block), **11 temas**;
  - duas resoluções de tempo: **dia** e **hora**.
- **Visual:** duas colunas (estruturada × não estruturada) com os números grandes.
- **Fonte:** seção 3.

### Slide 4 — O pipeline em 6 passos
- **Mensagem:** cada passo existe para evitar uma forma de autoengano.
- **Conteúdo:** coleta (HuggingFace) → auditoria anti-vazamento → notícias (tom ajustado pela fonte, temas, dia e hora) → EDA e estudo de eventos → comparação A/B/C → robustez (5 anos e regimes).
- **Destaque:** o exemplo do CPI. O dado de janeiro aparecia em 01/01, mas só é divulgado por volta de 15/02; corrigimos com a defasagem de publicação (45 dias nos EUA, 55 nos demais).
- **Visual:** fluxo horizontal de 6 caixas, com os passos 2 e 6 destacados. É uma versão simplificada do fluxograma do `pipeline3.md`; não cole o diagrama inteiro.
- **Fonte:** seção 4.

### Slide 5 — Primeira pista: a notícia reage ao preço
- **Mensagem:** "as notícias contam o que já aconteceu".
- **Conteúdo:**
  - Granger: retorno do BTC → tom, **p < 0,001**; tom → retorno, não significativo;
  - estudo de eventos: o BTC acumula **+4% nos 5 dias antes** dos choques positivos de tom (placebo: p = 0,004) e **nada depois**;
  - nenhum dos 11 temas antecipa o preço (22 testes, com correção de Holm).
- **Visual:** `fig_apres_05_eventos.png`.
- **Fala:** "Se a notícia vem depois do preço, é difícil que ela ajude a prevê-lo. Mas uma pista não é prova: o resto da apresentação testa isso fora da amostra."
- **Fonte:** seção 5.

### Slide 6 — O teste: com e sem notícias, em três tarefas
- **Mensagem:** só as features mudam; todo o resto é igual.
- **Conteúdo:**
  - A (sem notícias, 77 features) × B (+ notícias diárias, 87) × C (+ notícias por hora, 87);
  - três tarefas: **volatilidade** dos próximos 7 dias; **direção** do dia seguinte; **compra/manter/venda** (limiar de 0,30%, o custo de ida e volta);
  - **regra fixada antes de rodar:** as notícias só entram se superarem A com p < 0,05 após a correção de Holm, em testes pareados.
- **Visual:** três blocos empilhados (A; A + diárias; A + horárias) e, ao lado, as 3 tarefas como ícones.
- **Fonte:** seção 6.

### Slide 7 — Como avaliamos: 5 anos de teste e 4 regimes
- **Mensagem:** um resultado só vale se se repetir em anos e mercados diferentes.
- **Conteúdo:**
  - **walk-forward aninhado:** para cada ano de 2021 a 2025, o modelo é escolhido só com os anos anteriores e testado naquele ano (cerca de 1.820 dias de teste);
  - os anos são muito diferentes: volatilidade média de 75% ao ano em 2021 e de 38% em 2025;
  - **regimes:** volatilidade alta (45% dos dias) × baixa (55%); tendência de alta (61%) × de queda (39%).
- **Visual:** `fig_apres_07_walk_forward.png` e, ao lado, uma grade 2×2 dos regimes (montada no slide, com as porcentagens de dias).
- **Fala:** "Isso responde à pergunta: e se 2025 foi um ano atípico?"
- **Fonte:** seção 6.

### Slide 8 — A volatilidade é previsível
- **Mensagem:** um modelo simples (HAR-X) prevê o risco da semana seguinte melhor que as referências.
- **Conteúdo:**
  - R² de **0,31** contra a média histórica, e de **0,10** contra a média do último ano (a referência mais difícil);
  - supera a média do último ano em **4 de 5 anos** (Diebold-Mariano: p = 0,035);
  - empata com o GARCH na QLIKE e erra significativamente menos que ele no erro quadrático;
  - o que mais importa é o histórico do próprio BTC; mercado e macro acrescentam pouco.
- **Visual:** `fig_apres_08_vol_por_ano.png`. Se sobrar espaço, uma tabela pequena com 3 linhas (média do último ano, GARCH, HAR-X): R² contra a média do último ano e QLIKE.
- **Fala:** explicar por que há dois R². "Parte do 0,31 vem só de acompanhar o nível do regime, o que uma média recente também faz. O ganho real é o 0,10, e ele é significativo."
- **Fonte:** seção 7.

### Slide 9 — ...principalmente quando o mercado está turbulento
- **Mensagem:** o modelo é útil justamente quando o risco importa.
- **Conteúdo:**
  - na **volatilidade alta**, a QLIKE cai de **0,624** (média do último ano) para **0,333** (HAR-X): **quase pela metade**;
  - na **volatilidade baixa**, a média do último ano é tão boa quanto o modelo, ou melhor (0,462 × 0,544);
  - o mesmo padrão aparece na tendência de alta (0,566 → 0,377) × de queda.
- **Visual:** `fig_apres_09_regime_qlike.png`.
- **Fonte:** seção 7 (tabela de regimes).

### Slide 10 — A direção é quase imprevisível
- **Mensagem:** prever **quanto** o preço vai mexer é cerca de **3 vezes** mais fácil que prever **para que lado**.
- **Conteúdo:**
  - direção: AUC de **0,53** (acaso: 0,50), acima de 0,5 em todos os 5 anos: uma vantagem pequena, mas consistente;
  - compra/manter/venda: acurácia balanceada de **0,38** (acaso: 0,33);
  - mesma métrica, dentro de cada ano: ganho sobre o acaso de **+0,11** no risco × **+0,03** na direção;
  - coerente com mercados eficientes: a direção já está no preço; o risco tem memória.
- **Visual:** `fig_apres_10_vol_vs_direcao.png`.
- **Fonte:** seções 8 e 9.

### Slide 11 — As notícias não agregam
- **Mensagem:** nem por dia, nem por hora, em nenhum ano, em nenhum regime.
- **Conteúdo:**
  - nenhum ganho significativo das notícias em nenhuma das 3 tarefas, nos 5 anos de teste;
  - em vários casos, elas **pioram** o modelo: na volatilidade, B piora a QLIKE (p Holm = 0,001) e C piora o erro quadrático (p Holm = 0,004); na direção, C reduz a AUC do LightGBM em 0,019 (p Holm = 0,012);
  - o dado horário não revelou um sinal escondido: é o que mais piora.
- **Visual:** `fig_apres_11_noticias.png`. Opcional, se a banca perguntar pelos regimes: `fig_regime_delta.png`.
- **Fonte:** seção 10.

### Slide 12 — A hipótese que caiu
- **Mensagem:** sem o protocolo, teríamos apresentado um falso positivo.
- **Conteúdo:** três números grandes, em sequência:
  1. **+0,030** na validação (2020–2024): compra/venda com notícias diárias, p < 0,001 após Holm, melhor em todos os 5 anos;
  2. **−0,009** no teste único em 2025 (p = 0,37): o ganho desapareceu;
  3. **−0,005** no walk-forward aninhado (p = 0,61): o processo que adotou as notícias em 2024 e 2025 não superou o modelo sem elas.
- **Visual:** `fig_apres_12_hipotese.png` (os três números com o IC 95%: só o primeiro não cruza o zero).
- **Fala:** citar o sinal de alerta (a regressão logística ia no sentido oposto) e fechar: "É exatamente o tipo de resultado que torna a literatura de sentimento pouco confiável."
- **Fonte:** seção 11.

### Slide 13 — E no dinheiro?
- **Mensagem:** ficar fora do mercado num ano ruim não é o mesmo que prever.
- **Conteúdo:**
  - em 2025, o buy & hold perdeu 7,7%; o compra/venda **sem** notícias ganhou 7,3%, e **com** notícias, 3,3%;
  - as estratégias ativas perderam menos porque ficaram boa parte do tempo fora do mercado (comprado em só 30% a 54% dos dias), não porque acertaram a direção;
  - mesmo no backtest, a versão sem notícias foi melhor;
  - de 2020 a 2025, nenhuma estratégia superou o buy & hold (Sharpe de 0,99 × no máximo 0,91).
- **Visual:** `fig_final_backtest.png`.
- **Fonte:** seção 12.

### Slide 14 — Da proposta ao resultado
- **Mensagem:** a pergunta mudou por causa dos dados, e isso é parte do resultado.
- **Conteúdo:** tabela resumida da seção 14, com uma linha por item da proposta e um símbolo de status (✅ feito, 🔄 transformado, ⏭️ próximo passo):
  - volatilidade ✅; compra e venda ✅ (resultado negativo); sentimento 🔄 (virou "antecipa ou reage?"); estudo de eventos ✅; regimes 🔄 (viraram regimes de mercado); rendimento on-chain e RBM/BAM ⏭️.
- **Frase de fechamento:** "Começamos perguntando se dava para prever o Bitcoin com macro e notícias. Terminamos sabendo o que é previsível (o risco, não a direção) e o que as notícias carregam (o passado, não o futuro)."
- **Fonte:** seção 14.

### Slide 15 — Conclusão: contribuições e próximos passos
- **Mensagem:** retomar a frase da seção 1.
- **Conteúdo:**
  - **3 contribuições:** (1) um resultado negativo confiável: a notícia reage ao preço; (2) um protocolo reaproveitável contra o autoengano; (3) onde olhar: o risco, sobretudo na turbulência;
  - **para quem importa:** investidores (sentimento é termômetro, não sinal), gestão de risco (a volatilidade é previsível com dados públicos) e pesquisa (o protocolo);
  - **próximos passos:** modelo horário com preço do BTC por hora; eventos agendados (FOMC, CPI, ETFs); prever regimes de estresse.
- **Visual:** 3 cartões, um por contribuição, e uma faixa menor com os próximos passos.
- **Fonte:** seções 1, 13 e 16.

### Slides de reserva (depois do "Obrigado"; não contam nos 15)
- **R1 — Limitações:** os 7 itens da seção 15, para responder às perguntas da banca.
- **R2 — Tabelas completas:** a tabela de modelos de volatilidade (seção 7) e a tabela de notícias × A com os p-valores de Holm (seção 10).

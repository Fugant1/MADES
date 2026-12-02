# Market Analysis Driven by Event Study
Análise Financeira do preço do Bitcoin baseado em indicadores macroeconômicos e indicadores sociais, com base em sentimento e discursos de notícias.

SSC0957 - Prática em Ciência de Dados II
2026 - Professor Alexandre Delbem

Alunos:
VICTOR SILVA BOTELHO - 15645421  
LEONARDO DORO DEMORE - 15674786  
JULIO CESAR A. A. FUGANTI - 15638592

---

## Resumo

O MADES investiga o que é possível prever sobre o Bitcoin a partir de duas trilhas de dados heterogêneos. A primeira é mercado e macroeconomia de 11 países (43 séries, 2016–2025, com frequências mensal e diária). A segunda é o noticiário capturado pelo GDELT (79 mil notícias de 5 veículos, 2017–2026, com resolução horária). As duas trilhas foram alinhadas no tempo sem vazamento de informação futura. Sobre essa base aplicamos um estudo de eventos e modelos de previsão para a **volatilidade** e a **direção** do preço. Comparamos três versões de cada modelo: sem notícias, com notícias diárias e com notícias horárias.

**Conclusão em uma frase:** o que é previsível no Bitcoin é o **risco** (a volatilidade, sobretudo na turbulência), não a **direção**; e as notícias **reagem** ao preço em vez de antecipá-lo, por isso não melhoram nenhum dos modelos.

---

## 1. Proposta e o que mudou

A proposta inicial (Entrega 1) era prever a volatilidade e o rendimento (*yield*) do Bitcoin a partir de indicadores macroeconômicos em cenários de estresse, combinando estudo de eventos e análise de sentimento. A pergunta mudou **por causa dos dados**, e essa mudança é parte do resultado:

| Proposta inicial | O que aconteceu |
|---|---|
| Prever a **volatilidade** | ✅ Feito (modelos HAR-X e GARCH). Virou o centro do resultado |
| Prever o **rendimento (yield/APY)** com dados *on-chain* | Descartado na coleta: quebraria a simetria entre os 11 países. O foco passou a ser o preço |
| **Classificador de compra/venda** | ✅ Feito, com resultado negativo: a direção é quase imprevisível |
| **Sentimento** de notícias como sinal | Virou a pergunta central: a notícia **antecipa ou reage** ao preço? (Reage.) |
| **Estudo de eventos** | ✅ Feito com choques de tom das notícias, com teste placebo |
| **Regimes econômicos** (ANOVA) | Virou a avaliação dos modelos por **regime de mercado** (volatilidade alta/baixa, alta/baixa de preço) |
| Redes **RBM/BAM** para "padrões extremos" | Não feito. Fica como próximo passo, agora sobre um alvo que se mostrou previsível |

<details>
<summary>Texto original da proposta (Entrega 1)</summary>

Previsão de Volatilidade e Rendimento (Yield) de Bitcoin a partir de Indicadores Macroeconômicos em Cenários de Estresse, Estudos de Eventos e Análise de Sentimento.

A ideia é cruzar o comportamento do Bitcoin com indicadores da economia tradicional, análise de sentimento e estudos de eventos para encontrar padrões, distorções e correlações.
- Múltiplas fontes de dados heterogêneas: APIs de exchanges para volume e preços de fechamento, dados de protocolos on-chain para taxas de recompensa (yield), e fontes governamentais (como o Banco Central) para taxas de juros fiduciárias e inflação.
- Muitas variáveis e critérios: Preço, volume de transações em 24h, APY (Annual Percentage Yield), taxa Selic/Fed Funds rate, e índices de volatilidade (VIX).
- Resolução espaço-temporal distintas: Nosso grande desafio técnico. Dados macroeconômicos costumam ser divulgados mensalmente ou a cada 45 dias, enquanto dados de mercado rodam a cada minuto ou hora. Precisamos tratar essas frequências distintas.
- Qualidade, quantidade e erros grosseiros: Vamos precisar lidar com flash crashes (quedas abruptas de preço por erro de liquidez), falhas de API ou lacunas de dados em dias de manutenção de redes.
- Análise do comportamento Principal: Avaliar a tendência geral de correlação entre o aperto monetário tradicional e a fuga de capital (ou busca por yields alternativos) nos ativos digitais. É possível aplicar análises de variância (ANOVA) e estatística inferencial para validar se diferentes regimes econômicos alteram significativamente os rendimentos.
- Modelagem de casos especiais (Extremos): Usar arquiteturas neurais, como Restricted Boltzmann Machines (RBM) ou Redes BAM, para tentar reconhecer os "padrões extremos" que antecedem choques de liquidez ou picos anômalos de rentabilidade no mercado.

</details>

---

## 2. Como foi conduzido

1. **Coleta.** Dados estruturados de FRED, yfinance, BoE, BCB, BoC e StatCan para 11 países (G8 + BRICS, sem a Rússia). Notícias sobre Bitcoin via GDELT/BigQuery. As bases foram publicadas no HuggingFace, e o código da coleta original foi mantido.
2. **Auditoria contra vazamento.** Cada série macro só entra no modelo depois da sua data real de divulgação (defasagem de publicação). Sem ela, por exemplo, o modelo veria a inflação dos EUA cerca de 45 dias antes de ela ser divulgada.
3. **Processamento das notícias.** Tom ajustado pela fonte, 11 clusters temáticos e agregação em escala diária e horária.
4. **Análise exploratória e estudo de eventos.** Testes de causalidade de Granger entre preço e tom das notícias; retornos anormais em torno de choques de tom, com placebo.
5. **Modelagem com ablação A/B/C.** Três versões de cada modelo: A = sem notícias, B = notícias diárias, C = notícias horárias. Alvos: a volatilidade de 7 dias (HAR-X, comparado com GARCH) e a direção do preço (logit e LightGBM, binário e compra/manter/venda). A validação é *walk-forward* por ano com embargo de 7 dias. As diferenças entre modelos passam por bootstrap em blocos, Diebold-Mariano e correção de Holm.
6. **Teste confirmatório e robustez.** Hold-out em 2025, *walk-forward* aninhado em 5 anos de teste (2021–2025), comparação com referências fortes (média recente e GARCH) e análise por regime de mercado.

---

## 3. Principais resultados

| Pergunta | Resposta | Evidência |
|---|---|---|
| As notícias antecipam o preço? | **Não, reagem a ele** | O preço causa o tom no sentido de Granger (p < 0,001), mas o contrário não ocorre. O BTC sobe +4% nos 5 dias **antes** de choques positivos de tom (placebo p = 0,004) e nada depois |
| A volatilidade é previsível? | **Sim, sobretudo na turbulência** | R² de 0,10 contra a média do último ano (DM p = 0,035), positivo em 4 de 5 anos. Com volatilidade alta, a perda QLIKE cai quase à metade (0,33 vs. 0,62). Empata com o GARCH em QLIKE e o supera em MSE |
| A direção é previsível? | **Muito pouco** | AUC de 0,53 (IC 0,51–0,55), acima de 0,5 nos 5 anos. Compra/manter/venda: acurácia balanceada de 0,38, contra 0,33 do acaso. A volatilidade é cerca de 3× mais previsível que a direção |
| As notícias melhoram os modelos? | **Não** | Nenhum ganho significativo em nenhum ano ou regime. As notícias horárias **pioram** a direção (ΔAUC −0,019, Holm p = 0,012) e a volatilidade |
| Alguma estratégia supera o *buy & hold*? | Não de forma confiável | O backtest de 2025 é apenas descritivo: as estratégias perderam menos por ficarem fora do mercado |

**A hipótese que caiu.** Na validação (2020–2024), o modelo de compra/manter/venda com notícias diárias superou o modelo sem notícias (+0,030, Holm p < 0,001). No teste confirmatório de 2025, a diferença sumiu (−0,009, p = 0,37), e o *walk-forward* aninhado confirmou o resultado nulo. Esse é o motivo de separar a seleção do modelo do teste.

**Contribuição.** Uma base heterogênea (11 países, 3 frequências, notícias horárias) alinhada sem vazamento e reprodutível de ponta a ponta. Uma resposta direta à pergunta "a notícia antecipa ou reage?". E resultados negativos bem testados, que valem tanto quanto os positivos num projeto investigativo.

**Limitações principais:** o ganho de volatilidade é modesto contra referências fortes e nulo em períodos calmos; o GDELT cobre só 5 veículos, com lacunas, e não inclui redes sociais; os hiperparâmetros são fixos.

---

## 4. Como ler o projeto

**Ordem sugerida de leitura:**

1. **Este README**: a visão geral.
2. **[pipeline1.md](pipeline1.md)**: da definição do tema à base pronta (escolha de países e fontes, coleta e unificação).
3. **[pipeline2.md](pipeline2.md)**: auditoria de vazamento, integração das trilhas, estudo de eventos e modelos *baseline*.
4. **[pipeline3.md](pipeline3.md)**: ablação A/B/C, teste em 2025, *walk-forward* aninhado, regimes, conclusões e como reproduzir.
5. **[apresent_final.md](apresent_final.md)**: síntese em formato de apresentação, com todas as métricas.

Os três `pipeline*.md` registram cada decisão (o que foi escolhido, por quê e o que foi descartado) e têm um fluxograma do trecho correspondente.

**Onde está cada coisa:**

| O quê | Onde |
|---|---|
| Coleta (FRED, yfinance, bancos centrais, GDELT) | [MADES/sources/data_collection/](MADES/sources/data_collection/) |
| Tratamento, defasagem de publicação, notícias e integração | [MADES/sources/data_processing/](MADES/sources/data_processing/) |
| Features, modelos, testes estatísticos e scripts de cada experimento | [MADES/sources/modeling/](MADES/sources/modeling/): `news_ablation.py` (A/B/C), `final_model.py` (2025), `nested_walk_forward.py` (robustez e regimes) |
| Análise exploratória, estudo de eventos e *baseline* | [MADES/sources/notebooks/](MADES/sources/notebooks/): `news_processing`, `integrated_eda`, `modeling_baseline` (`struc_data` e `nstructured_data` são da Entrega 1) |
| Resultados (tabelas CSV e figuras) | [MADES/sources/results/](MADES/sources/results/) |
| Fontes e dicionário de dados | [MADES/notes/data_source.md](MADES/notes/data_source.md) |
| Apresentações entregues | [MADES/presentations/](MADES/presentations/) |

**Reproduzir:** as bases vêm do HuggingFace por padrão, e os resultados são determinísticos (sementes fixas). A partir de `MADES/sources`, com as dependências de `requirements.txt` instaladas:

```bash
python -m data_processing.struc_data_processing   # base estruturada
python -m data_processing.nlp_processing          # notícias diárias e horárias
python -m data_processing.integration             # integração
python -m modeling.news_ablation                  # A/B/C na validação 2020–2024
python -m modeling.final_model                    # teste em 2025
python -m modeling.nested_walk_forward            # walk-forward aninhado e regimes (~5 min)
```

Os comandos que refazem a coleta a partir das fontes originais (chaves de API necessárias) estão em [pipeline3.md](pipeline3.md#como-reproduzir).

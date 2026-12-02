"""
Comparação A/B/C: as notícias agregam desempenho ao modelo?

Mesmos alvos, mesma validação e mesmos algoritmos; só muda o conjunto de features:
    A    sem notícias (BTC + mercado/macro)
    B    A + notícias diárias (núcleo de 10 features de tom e atenção)
    C    A + notícias horárias (10 features construídas a partir da base horária)
    B+C  A + as duas (sensibilidade)

Validação: walk-forward por ano, 2020 a 2024. O ano de 2025 NÃO é usado aqui:
fica reservado para o teste final (final_model.py), para que a escolha do modelo
não seja feita no mesmo período em que ele é avaliado.

Regra de decisão (definida antes de rodar): um conjunto com notícias só é adotado
no modelo final se superar A com p-valor < 0,05 após correção de Holm (ΔAUC
pareado por bootstrap em blocos na direção; Diebold-Mariano na volatilidade).
Caso contrário, o modelo final usa A.

Compra/venda (3 classes, τ = 0,30%, o objetivo original do projeto): mesmo
critério, com a diferença pareada da acurácia balanceada. Esta regra foi fixada
depois de ver os resultados da validação, mas ANTES de tocar em 2025; por isso o
resultado de 3 classes é tratado como hipótese a confirmar no teste final.

Entradas: data/integrated_dataframe.csv, data/news_hourly.csv, data/news_clusters.csv
Saídas:   results/ablation_*.csv e results/fig_ablation_*.png

Uso (a partir de MADES/sources):
    python -m modeling.news_ablation
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modeling.features import load_modeling_data
from modeling import models as M

warnings.filterwarnings("ignore")

SOURCES = Path(__file__).resolve().parents[1]
DATA_DIR = SOURCES / "data"
RESULTS_DIR = SOURCES / "results"

VALIDATION_YEARS = list(range(2020, 2025))
HOLDOUT_YEARS = [2025]
ALPHA = 0.05
NEWS_SETS = ["B", "C", "B+C"]


def feature_sets(groups):
    """Conjuntos A/B/C para cada tarefa. A volatilidade parte do HAR-X enxuto da baseline."""
    dia, hora = groups["noticias_diarias"], groups["noticias_horarias"]
    base_dir = groups["btc"] + groups["mercado_macro"]
    base_vol = groups["mercado_vol"]
    return {
        "direcao": {"A": base_dir, "B": base_dir + dia, "C": base_dir + hora, "B+C": base_dir + dia + hora},
        "volatilidade": {"A": base_vol, "B": base_vol + dia, "C": base_vol + hora, "B+C": base_vol + dia + hora},
    }


# ----------------------------------------------------------------------------

# As funções predict_* geram as previsões walk-forward; as funções *_tests calculam as
# métricas e os testes sobre previsões já prontas. A separação permite reaproveitar a
# mesma regra de decisão em qualquer conjunto de anos (ver nested_walk_forward.py).

def predict_volatility(df, data, sets, years):
    vp = M.volatility_walk_forward(data, sets, test_years=years, lgbm=False)
    # GARCH(1,1)-t como referência clássica (reestimado a cada ano, só com o passado)
    vp["GARCH"] = M.garch_forecast(np.log(df["BTC_Close"]).diff(), test_years=years).reindex(vp.index)
    return vp.dropna()


def predict_direction(data, sets, years, target="target_up"):
    return M.direction_walk_forward(data, sets, target, years)


def run_volatility(df, data, sets):
    vp = predict_volatility(df, data, sets, VALIDATION_YEARS)
    return (vp,) + volatility_tests(vp)


def volatility_tests(vp):
    geral, por_ano = M.volatility_metrics(vp)
    geral = geral.drop(index="media_treino")
    extra = M.volatility_ranking_metrics(vp)

    linhas = []
    for s in NEWS_SETS:
        stat, p = M.diebold_mariano(vp["real"], vp[f"HARX_{s}"], vp["HARX_A"])
        linhas.append({"comparacao": f"{s} vs A", "dm": stat, "p_valor": p})
    stat, p = M.diebold_mariano(vp["real"], vp["HARX_C"], vp["HARX_B"])
    linhas.append({"comparacao": "C vs B", "dm": stat, "p_valor": p})
    dm = pd.DataFrame(linhas).set_index("comparacao")
    news_vs_a = [f"{s} vs A" for s in NEWS_SETS]
    dm.loc[news_vs_a, "p_holm"] = M.holm(dm.loc[news_vs_a, "p_valor"])
    # DM < 0: o primeiro modelo da comparação erra menos
    dm["melhor"] = np.where(dm["dm"] < 0, dm.index.str.split(" vs ").str[0], dm.index.str.split(" vs ").str[1])
    stat, p = M.diebold_mariano(vp["real"], vp["HARX_A"], vp["GARCH"])
    dm.loc["A vs GARCH", ["dm", "p_valor", "melhor"]] = [stat, p, "A" if stat < 0 else "GARCH"]
    stat, p = M.diebold_mariano(vp["real"], vp["HARX_A"], vp["HAR"])
    dm.loc["A vs HAR", ["dm", "p_valor", "melhor"]] = [stat, p, "A" if stat < 0 else "HAR"]
    return geral, extra, por_ano, dm


def run_direction(data, sets):
    dp = predict_direction(data, sets, VALIDATION_YEARS)
    return (dp,) + direction_tests(dp)


def direction_tests(dp):
    met = M.direction_metrics(dp).drop(index="maioria")

    linhas = []
    for algo in ["logit", "LGBM"]:
        comps = [(s, "A") for s in NEWS_SETS] + [("C", "B")]
        bloco = []
        for a, b in comps:
            r = M.delta_auc(dp["real"], dp[f"{algo}_{a}_proba"], dp[f"{algo}_{b}_proba"])
            bloco.append({"algoritmo": algo, "comparacao": f"{a} vs {b}", **r})
        p_holm = M.holm([x["p_valor"] for x in bloco[:3]])
        for x, ph in zip(bloco[:3], p_holm):
            x["p_holm"] = ph
        linhas += bloco
    delta = pd.DataFrame(linhas).set_index(["algoritmo", "comparacao"])

    # AUC por ano: o resultado se repete ou depende de um ano só?
    from sklearn.metrics import roc_auc_score
    por_ano = pd.DataFrame({
        y: {c[:-6]: roc_auc_score(g["real"], g[c]) for c in dp.columns if c.endswith("_proba") and "maioria" not in c}
        for y, g in dp.groupby(dp.index.year)
    })
    return met, delta, por_ano


def run_three_class(data, sets):
    """Objetivo original do projeto: compra / manter / venda com τ = 0,30%."""
    return three_class_tests(predict_direction(data, sets, VALIDATION_YEARS, "target_class"))


def three_class_tests(pc, diagnostico=True):
    met = M.direction_metrics(pc).drop(index="maioria")[["acuracia_balanceada", "f1_macro"]]

    # Diferença pareada da acurácia balanceada em relação a A (mesmo teste da AUC)
    linhas = []
    for algo in ["logit", "LGBM"]:
        bloco = [{"algoritmo": algo, "comparacao": f"{s} vs A",
                  **M.delta_metric(pc["real"], pc[f"{algo}_{s}_pred"], pc[f"{algo}_A_pred"])} for s in NEWS_SETS]
        for x, ph in zip(bloco, M.holm([x["p_valor"] for x in bloco])):
            x["p_holm"] = ph
        linhas += bloco
    delta = pd.DataFrame(linhas).set_index(["algoritmo", "comparacao"])
    if not diagnostico:
        return met, delta, None

    # Diagnóstico: o ganho vem de prever mais "manter" (a classe rara) ou de acertar mais?
    from sklearn.metrics import recall_score
    mov = pc["real"] != 0
    diag = []
    for c in [c for c in pc.columns if c.endswith("_pred") and "maioria" not in c]:
        pred = pc[c]
        rec = recall_score(pc["real"], pred, labels=[-1, 0, 1], average=None)
        k = mov & (pred != 0)
        diag.append({"modelo": c[:-5],
                     "prev_venda_%": (pred == -1).mean() * 100, "prev_manter_%": (pred == 0).mean() * 100,
                     "prev_compra_%": (pred == 1).mean() * 100,
                     "recall_venda": rec[0], "recall_manter": rec[1], "recall_compra": rec[2],
                     "acerto_direcao_dias_com_movimento": (pred[k] == pc["real"][k]).mean(),
                     "n_dias_com_movimento_previsto": int(k.sum())})
    diag = pd.DataFrame(diag).set_index("modelo")
    for s in ["A"] + NEWS_SETS:   # acurácia balanceada por ano (consistência entre anos)
        from sklearn.metrics import balanced_accuracy_score
        for y, g in pc.groupby(pc.index.year):
            for algo in ["logit", "LGBM"]:
                diag.loc[f"{algo}_{s}", f"acur_bal_{y}"] = balanced_accuracy_score(g["real"], g[f"{algo}_{s}_pred"])
    dist = (pc["real"].value_counts(normalize=True) * 100).rename({-1.0: "venda", 0.0: "manter", 1.0: "compra"})
    diag.attrs["distribuicao_real_%"] = dist.round(1).to_dict()
    return met, delta, diag


def hourly_vs_daily_corr(data, groups):
    """Quanto as features horárias são novas em relação às diárias (máx. |correlação|, 2020-2025)."""
    d = data.loc["2020":"2025"]
    hora, dia = groups["noticias_horarias"], groups["noticias_diarias"]
    c = d[hora + dia].corr().loc[hora, dia].abs()
    return pd.DataFrame({"max_abs_corr_com_diarias": c.max(axis=1), "feature_diaria_mais_parecida": c.idxmax(axis=1)})


def decide(vol_dm, dir_delta, dir_met, tres, tres_delta, nota="a confirmar em 2025"):
    """Aplica a regra de decisão descrita no topo do arquivo."""
    algo = max(["logit", "LGBM"], key=lambda a: dir_met.loc[f"{a}_A", "auc"])
    linhas = []
    for tarefa, tabela in [("direcao", dir_delta.loc[algo]), ("volatilidade", vol_dm)]:
        escolhido, motivo = "A", "nenhum conjunto com notícias superou A após a correção de Holm"
        candidatos = []
        for s in NEWS_SETS:
            row = tabela.loc[f"{s} vs A"]
            melhora = row["delta_auc"] > 0 if tarefa == "direcao" else row["dm"] < 0
            if melhora and row["p_holm"] < ALPHA:
                candidatos.append((row["p_holm"], s))
        if candidatos:
            escolhido = min(candidatos)[1]
            motivo = f"{escolhido} superou A (p Holm = {min(candidatos)[0]:.3f})"
        linhas.append({"tarefa": tarefa, "conjunto": escolhido,
                       "algoritmo": algo if tarefa == "direcao" else "HAR-X (Ridge)", "motivo": motivo})

    # Compra/venda: para cada algoritmo, A ou o conjunto com notícias que o supera com
    # significância; entre esses, o de maior acurácia balanceada
    opcoes = []
    for a in ["logit", "LGBM"]:
        opcoes.append((tres.loc[f"{a}_A", "acuracia_balanceada"], a, "A", "sem ganho significativo das notícias"))
        for s in NEWS_SETS:
            row = tres_delta.loc[(a, f"{s} vs A")]
            if row["delta"] > 0 and row["p_holm"] < ALPHA:
                opcoes.append((tres.loc[f"{a}_{s}", "acuracia_balanceada"], a, s,
                               f"{s} superou A (Δ = {row['delta']:+.3f}, p Holm = {row['p_holm']:.3f}); "
                               + nota))
    _, a, s, motivo = max(opcoes)
    linhas.append({"tarefa": "compra_venda", "conjunto": s, "algoritmo": a, "motivo": motivo})
    return pd.DataFrame(linhas).set_index("tarefa")


# ----------------------------------------------------------------------------
# Gráficos (paleta de referência, ordem fixa: A azul, B laranja, C água, B+C amarelo)
# ----------------------------------------------------------------------------

COLORS = {"A": "#257de0", "B": "#f47230", "C": "#00b894", "B+C": "#f2a600"}
TEXT, TEXT2, GRID = "#191919", "#666666", "#e6e6e6"


def _style(ax):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=TEXT2, labelsize=9)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def plot_delta_auc(delta, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), sharex=True)
    for ax, algo in zip(axes, ["logit", "LGBM"]):
        d = delta.loc[algo].loc[[f"{s} vs A" for s in NEWS_SETS]]
        for i, (comp, row) in enumerate(d.iterrows()):
            s = comp.split(" vs ")[0]
            ax.plot([row["ic95_inf"], row["ic95_sup"]], [i, i], color=COLORS[s], lw=2, solid_capstyle="round")
            ax.scatter(row["delta_auc"], i, s=64, color=COLORS[s], edgecolor="white", linewidth=2, zorder=3)
            dv = 0.0 if abs(row["delta_auc"]) < 0.0005 else row["delta_auc"]
            ax.annotate(f"{dv:+.3f}  (p Holm {row['p_holm']:.2f})", (row["ic95_sup"], i),
                        xytext=(6, 0), textcoords="offset points", va="center", fontsize=8.5, color=TEXT)
        ax.axvline(0, color=TEXT2, lw=1, ls="--")
        ax.set_yticks(range(len(d)), [f"{c.split(' vs ')[0]} − A" for c in d.index], color=TEXT)
        ax.invert_yaxis()
        ax.set_title(f"{algo}", loc="left", fontsize=10, color=TEXT)
        ax.set_xlabel("ΔAUC em relação a A (IC 95%, bootstrap em blocos)", fontsize=9, color=TEXT2)
        _style(ax)
    fig.suptitle("Direção do dia seguinte: somar notícias a A muda a AUC? (validação 2020–2024)",
                 x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_vol_r2(por_ano, path):
    import matplotlib.pyplot as plt
    r2 = por_ano.pivot(index="ano", columns="modelo", values="r2_oos")
    fig, ax = plt.subplots(figsize=(9, 3.8))
    anos = r2.index.astype(int)
    ax.plot(anos, r2["HAR"], color=TEXT2, lw=1.5, ls="--", marker="o", ms=5, label="HAR (referência)")
    for s in ["A", "B", "C", "B+C"]:
        ax.plot(anos, r2[f"HARX_{s}"], color=COLORS[s], lw=2, marker="o", ms=8, markeredgecolor="white",
                markeredgewidth=2, label=f"HAR-X {s}")
    ax.axhline(0, color=GRID, lw=1)
    ax.set_xticks(anos)
    ax.set_ylabel("R² fora da amostra", fontsize=9, color=TEXT2)
    ax.legend(frameon=False, ncol=5, fontsize=8.5, loc="upper center", bbox_to_anchor=(0.5, -0.12))
    ax.set_title("Volatilidade dos próximos 7 dias: R² fora da amostra por ano (validação)",
                 loc="left", fontsize=11, color=TEXT)
    _style(ax)
    ax.grid(axis="y", color=GRID, lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------

def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    df, data, groups = load_modeling_data(DATA_DIR)
    sets = feature_sets(groups)
    print(f"Base: {data.index.min().date()} a {data.index.max().date()} | validação {VALIDATION_YEARS[0]}–"
          f"{VALIDATION_YEARS[-1]} | nº de features: "
          + ", ".join(f"{k} = {len(v)}" for k, v in sets["direcao"].items()))

    vp, vol_geral, vol_extra, vol_ano, vol_dm = run_volatility(df, data, sets["volatilidade"])
    dp, dir_met, dir_delta, dir_ano = run_direction(data, sets["direcao"])
    tres, tres_delta, tres_diag = run_three_class(data, sets["direcao"])
    corr_hd = hourly_vs_daily_corr(data, groups)
    decisao = decide(vol_dm, dir_delta, dir_met, tres, tres_delta)

    vol_geral.to_csv(RESULTS_DIR / "ablation_vol_metricas.csv")
    vol_extra.assign(vol_media_realizada_pp=vol_extra.attrs["vol_media_realizada_pp"]).to_csv(
        RESULTS_DIR / "ablation_vol_metricas_extra.csv")
    tres_diag.to_csv(RESULTS_DIR / "ablation_3classes_diagnostico.csv")
    corr_hd.to_csv(RESULTS_DIR / "ablation_corr_horarias_diarias.csv")
    vol_ano.to_csv(RESULTS_DIR / "ablation_vol_por_ano.csv", index=False)
    vol_dm.to_csv(RESULTS_DIR / "ablation_vol_diebold_mariano.csv")
    dir_met.to_csv(RESULTS_DIR / "ablation_dir_metricas.csv")
    dir_delta.to_csv(RESULTS_DIR / "ablation_dir_delta_auc.csv")
    dir_ano.to_csv(RESULTS_DIR / "ablation_dir_auc_por_ano.csv")
    tres.to_csv(RESULTS_DIR / "ablation_3classes.csv")
    tres_delta.to_csv(RESULTS_DIR / "ablation_3classes_delta.csv")
    decisao.to_csv(RESULTS_DIR / "ablation_decisao.csv")
    plot_delta_auc(dir_delta, RESULTS_DIR / "fig_ablation_delta_auc.png")
    plot_vol_r2(vol_ano, RESULTS_DIR / "fig_ablation_vol_r2.png")

    with pd.option_context("display.float_format", "{:.4f}".format, "display.width", 160):
        print("\n=== Volatilidade (HAR-X) ===\n", vol_geral)
        print(f"\nMétricas de ordenação (vol. média realizada: {vol_extra.attrs['vol_media_realizada_pp']:.1f}% a.a.)\n",
              vol_extra)
        print("\n", vol_dm)
        print("\n=== Direção (binária) ===\n", dir_met)
        print("\n", dir_delta)
        print("\nAUC por ano:\n", dir_ano)
        print("\n=== 3 classes (τ = 0,30%) ===\n", tres)
        print("\n", tres_delta)
        print("\nDiagnóstico (distribuição real %:", tres_diag.attrs["distribuicao_real_%"], ")\n", tres_diag.T)
        print("\nFeatures horárias x diárias:\n", corr_hd)
        print("\n=== Decisão ===\n", decisao.to_string())
    print(f"\nResultados salvos em {RESULTS_DIR}")


if __name__ == "__main__":
    main()

"""
Walk-forward aninhado e análise por regime.

Por que existe: o esquema "valida em 2020-2024, testa em 2025" tem um único ano de
teste. Se esse ano for atípico (2025 foi calmo: volatilidade média de 38% a.a.,
contra 56% em 2020-2024), o resultado reflete o ano, não o modelo.

1. Walk-forward aninhado: para cada ano de teste Y (2021 a 2025), a escolha do
   modelo (mesma regra de news_ablation.decide: notícias só entram se superarem A
   com p < 0,05 após Holm) é refeita usando SÓ os anos de 2020 a Y-1, e avaliada
   em Y. São 5 testes confirmatórios em vez de 1. O que se avalia é o PROCESSO de
   escolha, não um modelo específico.
   Como a previsão de cada ano já usa só os dados anteriores a ele, as previsões
   são calculadas uma vez para 2020-2025 e apenas a seleção muda com Y.

2. Métricas que não dependem do nível do regime (volatilidade): além do R² contra
   a média do treino (que um ano calmo infla), o R² contra a média RECENTE (últimos
   365 dias já conhecidos), a QLIKE (Patton, 2011) e métricas de ordenação.

3. Análise por regime: os dias de teste (2021-2025) são classificados com
   informação disponível no próprio dia:
     - volatilidade: vol. realizada de 30 dias acima/abaixo da sua mediana dos 365 dias anteriores
     - tendência: preço do BTC acima/abaixo da média móvel de 200 dias
   e as comparações A/B/C são refeitas dentro de cada regime (Holm sobre regimes x conjuntos).

Entradas: data/ (como news_ablation.py)
Saídas:   results/nested_*.csv, results/regime_*.csv, results/fig_nested_*.png, results/fig_regime_*.png

Uso (a partir de MADES/sources):
    python -m modeling.nested_walk_forward
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, balanced_accuracy_score

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modeling.features import load_modeling_data
from modeling import models as M
from modeling.news_ablation import (feature_sets, predict_volatility, predict_direction, volatility_tests,
                                    direction_tests, three_class_tests, decide, NEWS_SETS, DATA_DIR, RESULTS_DIR,
                                    COLORS, TEXT, TEXT2, GRID, _style)

warnings.filterwarnings("ignore")

FIRST_YEAR = 2020
OUTER_YEARS = list(range(2021, 2026))
ALL_YEARS = list(range(FIRST_YEAR, 2026))
SETS = ["A"] + NEWS_SETS
ALGOS = ["logit", "LGBM"]
# "recente" = média do alvo nos últimos 365 dias conhecidos: referência que acompanha o regime
VOL_MODELS = ["recente", "persistencia", "GARCH", "HAR"] + [f"HARX_{s}" for s in SETS] + ["PROCESSO"]


# ----------------------------------------------------------------------------
# 1. Seleção aninhada
# ----------------------------------------------------------------------------

def nested_selection(vp, dp, pc):
    """Para cada ano de teste Y, decide com 2020..Y-1 e guarda as previsões escolhidas para Y."""
    decisoes, vol_proc, dir_proc, cv_proc = [], [], [], []
    for y in OUTER_YEARS:
        inner = lambda x: x[(x.index.year >= FIRST_YEAR) & (x.index.year < y)]
        outer = lambda x: x[x.index.year == y]

        _, _, _, vol_dm = volatility_tests(inner(vp))
        dir_met, dir_delta, _ = direction_tests(inner(dp))
        tres, tres_delta, _ = three_class_tests(inner(pc), diagnostico=False)
        dec = decide(vol_dm, dir_delta, dir_met, tres, tres_delta, nota=f"testado em {y}")

        for tarefa, row in dec.iterrows():
            decisoes.append({"ano_teste": y, "anos_validacao": f"{FIRST_YEAR}-{y - 1}", "tarefa": tarefa,
                             **row.to_dict()})
        vol_proc.append(outer(vp)[f"HARX_{dec.loc['volatilidade', 'conjunto']}"])
        a, s = dec.loc["direcao", ["algoritmo", "conjunto"]]
        dir_proc.append(outer(dp)[[f"{a}_{s}_proba", f"{a}_{s}_pred"]].set_axis(["proba", "pred"], axis=1))
        a, s = dec.loc["compra_venda", ["algoritmo", "conjunto"]]
        cv_proc.append(outer(pc)[f"{a}_{s}_pred"])

    return (pd.DataFrame(decisoes).set_index(["ano_teste", "tarefa"]), pd.concat(vol_proc),
            pd.concat(dir_proc), pd.concat(cv_proc))


# ----------------------------------------------------------------------------
# 2. Métricas
# ----------------------------------------------------------------------------

def vol_table(V, modelos=VOL_MODELS):
    anual = lambda s: np.exp(s) * np.sqrt(365) * 100
    real = V["real"]
    alta = (real > real.median()).astype(int)
    linhas = []
    for m in modelos:
        p = V[m]
        linhas.append({"modelo": m,
                       "r2_vs_media_treino": M.r2_vs(real, p, V["media_treino"]),
                       "r2_vs_media_recente": M.r2_vs(real, p, V["recente"]),
                       "qlike": M.qlike(real, p).mean(),
                       "mae_pp": (anual(p) - anual(real)).abs().mean(),
                       "auc_mediana": roc_auc_score(alta, p),
                       "spearman": p.corr(real, method="spearman")})
    out = pd.DataFrame(linhas).set_index("modelo")
    out["n_dias"] = len(V)
    out["vol_media_realizada_pp"] = anual(real).mean()
    return out


def vol_tests(V):
    """DM com perda quadrática e com QLIKE: B/C/B+C vs A (Holm por perda) e referências."""
    linhas = []
    for perda, f in [("quadratica", lambda p: (V["real"] - p) ** 2), ("qlike", lambda p: M.qlike(V["real"], p))]:
        bloco = []
        for a, b in [(f"HARX_{s}", "HARX_A") for s in NEWS_SETS] + \
                    [("HARX_A", "HAR"), ("HARX_A", "GARCH"), ("HARX_A", "recente"), ("PROCESSO", "HARX_A")]:
            if np.allclose(V[a], V[b]):   # a seleção escolheu A em todos os anos: séries idênticas
                bloco.append({"perda": perda, "comparacao": f"{a} vs {b}", "dm": 0.0, "p_valor": 1.0,
                              "melhor": "idênticos"})
                continue
            stat, p = M.dm_test(f(V[a]), f(V[b]))
            bloco.append({"perda": perda, "comparacao": f"{a} vs {b}", "dm": stat, "p_valor": p,
                          "melhor": a if stat < 0 else b})
        for x, ph in zip(bloco[:3], M.holm([x["p_valor"] for x in bloco[:3]])):
            x["p_holm"] = ph
        linhas += bloco
    return pd.DataFrame(linhas).set_index(["perda", "comparacao"])


def dir_deltas(D, ref_proc="LGBM_A"):
    linhas = []
    for algo in ALGOS:
        bloco = [{"algoritmo": algo, "comparacao": f"{s} vs A",
                  **M.delta_auc(D["real"], D[f"{algo}_{s}_proba"], D[f"{algo}_A_proba"])} for s in NEWS_SETS]
        for x, ph in zip(bloco, M.holm([x["p_valor"] for x in bloco])):
            x["p_holm"] = ph
        linhas += bloco
    linhas.append({"algoritmo": "PROCESSO", "comparacao": f"PROCESSO vs {ref_proc}",
                   **M.delta_auc(D["real"], D["PROCESSO_proba"], D[f"{ref_proc}_proba"])})
    return pd.DataFrame(linhas).set_index(["algoritmo", "comparacao"])


def cv_table(C):
    linhas = []
    for c in [c for c in C.columns if c.endswith("_pred")]:
        inf, sup = M.metric_ci(C["real"], C[c])
        linhas.append({"modelo": c[:-5], "acuracia_balanceada": balanced_accuracy_score(C["real"], C[c]),
                       "ic95_inf": inf, "ic95_sup": sup})
    return pd.DataFrame(linhas).set_index("modelo")


def cv_deltas(C, ref_proc="LGBM_A"):
    linhas = []
    for algo in ALGOS:
        bloco = [{"algoritmo": algo, "comparacao": f"{s} vs A",
                  **M.delta_metric(C["real"], C[f"{algo}_{s}_pred"], C[f"{algo}_A_pred"])} for s in NEWS_SETS]
        for x, ph in zip(bloco, M.holm([x["p_valor"] for x in bloco])):
            x["p_holm"] = ph
        linhas += bloco
    linhas.append({"algoritmo": "PROCESSO", "comparacao": f"PROCESSO vs {ref_proc}",
                   **M.delta_metric(C["real"], C["PROCESSO_pred"], C[f"{ref_proc}_pred"])})
    return pd.DataFrame(linhas).set_index(["algoritmo", "comparacao"])


def per_year(V, D, C):
    linhas = []
    for y in OUTER_YEARS:
        v = vol_table(V[V.index.year == y])
        d, c = D[D.index.year == y], C[C.index.year == y]
        for m in VOL_MODELS:
            linhas.append({"ano": y, "tarefa": "volatilidade", "modelo": m,
                           **v.loc[m, ["r2_vs_media_treino", "r2_vs_media_recente", "qlike", "auc_mediana"]].to_dict(),
                           "vol_media_realizada_pp": v["vol_media_realizada_pp"].iloc[0]})
        for col in [c_ for c_ in d.columns if c_.endswith("_proba") and "maioria" not in c_]:
            linhas.append({"ano": y, "tarefa": "direcao", "modelo": col[:-6], "auc": roc_auc_score(d["real"], d[col])})
        for col in [c_ for c_ in c.columns if c_.endswith("_pred") and "maioria" not in c_]:
            linhas.append({"ano": y, "tarefa": "compra_venda", "modelo": col[:-5],
                           "acuracia_balanceada": balanced_accuracy_score(c["real"], c[col])})
    return pd.DataFrame(linhas)


# ----------------------------------------------------------------------------
# 3. Regimes
# ----------------------------------------------------------------------------

def regimes(df, data, index):
    """Classifica cada dia com informação disponível até o fechamento do próprio dia."""
    rv30 = data["btc_rv_30d"]
    med = rv30.shift(1).rolling(365, min_periods=180).median()
    sma200 = df["BTC_Close"].rolling(200).mean().reindex(data.index)
    close = df["BTC_Close"].reindex(data.index)
    r = pd.DataFrame({
        "volatilidade": np.where(rv30 > med, "vol alta", "vol baixa"),
        "tendencia": np.where(close >= sma200, "tendência de alta", "tendência de queda"),
    }, index=data.index)
    return r.reindex(index)


def regime_analysis(V, D, C, reg):
    grupos = [(dim, val) for dim in reg.columns for val in sorted(reg[dim].dropna().unique())]
    dias, vol_rows, vt_rows, dd_rows, cd_rows = [], [], [], [], []
    for dim, val in grupos:
        idx = reg.index[reg[dim] == val]
        v, d, c = V.loc[V.index.intersection(idx)], D.loc[D.index.intersection(idx)], C.loc[C.index.intersection(idx)]
        dias.append({"dimensao": dim, "regime": val, "n_dias": len(d), "%_dos_dias": len(d) / len(D) * 100,
                     "retorno_medio_dia_%": np.expm1(d["ret"]).mean() * 100 if "ret" in d else np.nan})
        vt = vol_table(v, ["recente", "HAR", "GARCH"] + [f"HARX_{s}" for s in SETS] + ["PROCESSO"])
        vol_rows.append(vt.assign(dimensao=dim, regime=val))
        for s in NEWS_SETS:
            for perda, f in [("quadratica", lambda p: (v["real"] - p) ** 2), ("qlike", lambda p: M.qlike(v["real"], p))]:
                stat, p = M.dm_test(f(v[f"HARX_{s}"]), f(v["HARX_A"]))
                vt_rows.append({"dimensao": dim, "regime": val, "perda": perda, "comparacao": f"{s} vs A",
                                "dm": stat, "p_valor": p, "melhor": s if stat < 0 else "A"})
        for algo in ALGOS:
            dd_rows.append({"dimensao": dim, "regime": val, "algoritmo": algo, "comparacao": "A (AUC)",
                            "delta_auc": roc_auc_score(d["real"], d[f"{algo}_A_proba"]) - 0.5})
            for s in NEWS_SETS:
                dd_rows.append({"dimensao": dim, "regime": val, "algoritmo": algo, "comparacao": f"{s} vs A",
                                **M.delta_auc(d["real"], d[f"{algo}_{s}_proba"], d[f"{algo}_A_proba"])})
                cd_rows.append({"dimensao": dim, "regime": val, "algoritmo": algo, "comparacao": f"{s} vs A",
                                **M.delta_metric(c["real"], c[f"{algo}_{s}_pred"], c[f"{algo}_A_pred"])})

    vt = pd.DataFrame(vt_rows)
    for perda in vt["perda"].unique():
        m = vt["perda"] == perda
        vt.loc[m, "p_holm"] = M.holm(vt.loc[m, "p_valor"])
    dd = pd.DataFrame(dd_rows)
    cd = pd.DataFrame(cd_rows)
    for tab in (dd, cd):
        for algo in ALGOS:
            m = (tab["algoritmo"] == algo) & tab["comparacao"].str.endswith("vs A")
            tab.loc[m, "p_holm"] = M.holm(tab.loc[m, "p_valor"])
    dd.loc[dd["comparacao"] == "A (AUC)", "comparacao"] = "A: AUC − 0,5 (ganho sobre o acaso)"
    return (pd.DataFrame(dias), pd.concat(vol_rows).reset_index().set_index(["dimensao", "regime", "modelo"]),
            vt.set_index(["dimensao", "regime", "perda", "comparacao"]),
            dd.set_index(["dimensao", "regime", "algoritmo", "comparacao"]),
            cd.set_index(["dimensao", "regime", "algoritmo", "comparacao"]))


# ----------------------------------------------------------------------------
# Gráficos (mesma identidade de cor: A azul, B laranja, C água, B+C amarelo)
# ----------------------------------------------------------------------------

def plot_per_year(py, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.2))
    v = py[py["tarefa"] == "volatilidade"].pivot(index="ano", columns="modelo", values="r2_vs_media_recente")
    d = py[py["tarefa"] == "direcao"].pivot(index="ano", columns="modelo", values="auc")
    anos = v.index.astype(int)
    for ax, tab, ref, prefix, titulo, ylab, base in [
        (axes[0], v, "GARCH", "HARX_", "Volatilidade: R² contra a média recente", "R² vs. média dos últimos 365 dias", 0),
        (axes[1], d, None, "LGBM_", "Direção (LightGBM): AUC por ano de teste", "AUC", 0.5),
    ]:
        if ref:
            ax.plot(anos, tab[ref], color=TEXT2, lw=1.5, ls="--", marker="o", ms=5, label="GARCH (referência)")
        for s in SETS:
            ax.plot(anos, tab[f"{prefix}{s}"], color=COLORS[s], lw=2, marker="o", ms=8, markeredgecolor="white",
                    markeredgewidth=2, label=s)
        ax.axhline(base, color=TEXT2, lw=1, ls=":")
        ax.set_xticks(anos)
        ax.set_title(titulo, loc="left", fontsize=10.5, color=TEXT)
        ax.set_ylabel(ylab, fontsize=9, color=TEXT2)
        _style(ax)
        ax.grid(axis="y", color=GRID, lw=0.8)
    axes[1].legend(frameon=False, fontsize=8.5, ncol=4, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    axes[0].legend(frameon=False, fontsize=8.5, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    fig.suptitle("Walk-forward aninhado: cada ano é um teste fora da amostra (2021–2025)",
                 x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_regimes(dd, cd, path):
    import matplotlib.pyplot as plt
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.6), sharey=True)
    for ax, tab, col, titulo in [(axes[0], dd, "delta_auc", "Direção: ΔAUC em relação a A"),
                                 (axes[1], cd, "delta", "Compra/venda: Δ acurácia balanceada em relação a A")]:
        t = tab.xs("LGBM", level="algoritmo").reset_index()
        t = t[t["comparacao"].isin(["B vs A", "C vs A"])]
        regs = list(dict.fromkeys(t["regime"]))
        for i, reg in enumerate(regs):
            for j, s in enumerate(["B", "C"]):
                row = t[(t["regime"] == reg) & (t["comparacao"] == f"{s} vs A")].iloc[0]
                yv = i + (j - 0.5) * 0.3
                ax.plot([row["ic95_inf"], row["ic95_sup"]], [yv, yv], color=COLORS[s], lw=2, solid_capstyle="round")
                ax.scatter(row[col], yv, s=56, color=COLORS[s], edgecolor="white", linewidth=2, zorder=3,
                           label=f"{s} − A" if i == 0 else None)
        ax.axvline(0, color=TEXT2, lw=1, ls="--")
        ax.set_yticks(range(len(regs)), regs, color=TEXT)
        ax.invert_yaxis()
        ax.set_title(titulo, loc="left", fontsize=10.5, color=TEXT)
        ax.set_xlabel("diferença (IC 95%, bootstrap em blocos)", fontsize=9, color=TEXT2)
        _style(ax)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, frameon=False, fontsize=9, ncol=2, loc="lower center")
    fig.suptitle("As notícias ajudam em algum regime de mercado? (LightGBM, dias de teste 2021–2025)",
                 x=0.01, ha="left", fontsize=11, color=TEXT)
    fig.tight_layout(rect=(0, 0.06, 1, 1))
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------

def main():
    RESULTS_DIR.mkdir(exist_ok=True)
    df, data, groups = load_modeling_data(DATA_DIR)
    sets = feature_sets(groups)

    print("Gerando as previsões walk-forward de 2020 a 2025...")
    vp = predict_volatility(df, data, sets["volatilidade"], ALL_YEARS)
    dp = predict_direction(data, sets["direcao"], ALL_YEARS)
    pc = predict_direction(data, sets["direcao"], ALL_YEARS, "target_class")

    print("Seleção aninhada (uma decisão por ano de teste)...")
    decisoes, vol_proc, dir_proc, cv_proc = nested_selection(vp, dp, pc)

    outer = lambda x: x[x.index.year.isin(OUTER_YEARS)].copy()
    V, D, C = outer(vp), outer(dp), outer(pc)
    V["PROCESSO"] = vol_proc
    V["recente"] = M.recent_benchmark(data).reindex(V.index)
    D["PROCESSO_proba"], D["PROCESSO_pred"] = dir_proc["proba"], dir_proc["pred"]
    D["ret"] = data.loc[D.index, "target_ret_1d"]
    C["PROCESSO_pred"] = cv_proc

    vol_res, vol_t = vol_table(V), vol_tests(V)
    dir_res = M.direction_metrics(D.drop(columns="ret"))
    dir_d = dir_deltas(D)
    cv_res, cv_d = cv_table(C), cv_deltas(C)
    py = per_year(V, D.drop(columns="ret"), C)
    # A AUC com os 5 anos juntos mistura anos de níveis muito diferentes (2021: 75% a.a.;
    # 2025: 38%) e fica inflada; a média das AUCs de cada ano mede só a ordenação dentro do ano
    pv = py[py["tarefa"] == "volatilidade"].groupby("modelo")
    vol_res["auc_mediana_media_dos_anos"] = pv["auc_mediana"].mean()
    vol_res["r2_vs_media_recente_anos_positivos"] = pv["r2_vs_media_recente"].apply(lambda x: int((x > 0).sum()))
    dir_res["auc_media_dos_anos"] = py[py["tarefa"] == "direcao"].groupby("modelo")["auc"].mean()
    dir_res["anos_com_auc_acima_de_0.5"] = py[py["tarefa"] == "direcao"].groupby("modelo")["auc"].apply(
        lambda x: int((x > 0.5).sum()))
    cv_res["acuracia_balanceada_media_dos_anos"] = py[py["tarefa"] == "compra_venda"].groupby("modelo")[
        "acuracia_balanceada"].mean()

    reg = regimes(df, data, D.index)
    r_dias, r_vol, r_volt, r_dir, r_cv = regime_analysis(V, D, C, reg)

    saidas = {"nested_decisoes": decisoes, "nested_vol_resumo": vol_res, "nested_vol_testes": vol_t,
              "nested_dir_resumo": dir_res, "nested_dir_delta": dir_d, "nested_3classes_resumo": cv_res,
              "nested_3classes_delta": cv_d, "regime_dias": r_dias, "regime_vol": r_vol,
              "regime_vol_testes": r_volt, "regime_dir_delta": r_dir, "regime_3classes_delta": r_cv}
    for nome, tab in saidas.items():
        tab.to_csv(RESULTS_DIR / f"{nome}.csv", index=nome not in ("regime_dias",))
    py.to_csv(RESULTS_DIR / "nested_por_ano.csv", index=False)
    plot_per_year(py, RESULTS_DIR / "fig_nested_por_ano.png")
    plot_regimes(r_dir, r_cv, RESULTS_DIR / "fig_regime_delta.png")

    with pd.option_context("display.float_format", "{:.4f}".format, "display.width", 200, "display.max_rows", 200,
                           "display.max_colwidth", 70):
        print("\n=== Decisões por ano de teste ===\n", decisoes[["conjunto", "algoritmo", "motivo"]])
        print("\n=== Volatilidade (2021–2025) ===\n", vol_res.drop(columns=["n_dias"]))
        print("\n", vol_t)
        print("\n=== Direção (2021–2025) ===\n", dir_res)
        print("\n", dir_d)
        print("\n=== Compra/venda (2021–2025) ===\n", cv_res)
        print("\n", cv_d)
        print("\n=== Por ano ===\n", py.pivot_table(index=["tarefa", "modelo"], columns="ano",
                                                    values=["r2_vs_media_recente", "auc", "acuracia_balanceada"]).round(3))
        print("\n=== Regimes ===\n", r_dias)
        print("\n", r_vol[["r2_vs_media_recente", "qlike", "auc_mediana"]])
        print("\n", r_volt)
        print("\n", r_dir)
        print("\n", r_cv)
    print(f"\nResultados salvos em {RESULTS_DIR}")


if __name__ == "__main__":
    main()

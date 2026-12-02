"""
Modelo final: treino até 2024 e teste em 2025 (ano reservado, não usado em
nenhuma escolha anterior).

Os modelos e conjuntos de features vêm da decisão da comparação A/B/C
(results/ablation_decisao.csv, gerado por news_ablation.py):
    - volatilidade dos próximos 7 dias: HAR-X (Ridge)
    - direção do dia seguinte (alta/baixa)
    - compra / manter / venda (τ = 0,30%), o objetivo original do projeto

No teste final:
    1. Métricas fora da amostra de cada modelo final, contra referências
       (HAR e GARCH na volatilidade; moeda/maioria na direção).
    2. Teste confirmatório da hipótese que nasceu na validação: o LightGBM de
       3 classes com notícias diárias (B) supera o mesmo modelo sem notícias (A)?
       É um teste único, por isso sem correção para múltiplas comparações.
    3. Para transparência, A/B/C também são reportados em 2025 (NÃO usados para escolher).
    4. Backtest descritivo de 2025, com custos.

Entradas: data/ (como news_ablation.py) e results/ablation_decisao.csv
Saídas:   results/final_*.csv e results/fig_final_*.png

Uso (a partir de MADES/sources):
    python -m modeling.final_model
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.metrics import confusion_matrix

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modeling.features import load_modeling_data
from modeling import models as M
from modeling.news_ablation import (feature_sets, DATA_DIR, RESULTS_DIR, HOLDOUT_YEARS, COLORS, TEXT, TEXT2,
                                    GRID, _style)

warnings.filterwarnings("ignore")

VOL_TARGET = 0.50   # alvo de volatilidade anual da carteira (mesmo da baseline)


def load_decision():
    path = RESULTS_DIR / "ablation_decisao.csv"
    if not path.exists():
        raise FileNotFoundError(f"'{path}' não encontrado. Rode antes: python -m modeling.news_ablation")
    return pd.read_csv(path, index_col="tarefa")


# ----------------------------------------------------------------------------

def test_volatility(df, data, sets, conj):
    vp = M.volatility_walk_forward(data, sets, test_years=HOLDOUT_YEARS, lgbm=False)
    vp["GARCH"] = M.garch_forecast(np.log(df["BTC_Close"]).diff(), test_years=HOLDOUT_YEARS).reindex(vp.index)
    vp = vp.dropna()
    vp["FINAL"] = vp[f"HARX_{conj}"]
    geral, _ = M.volatility_metrics(vp)
    geral = geral.drop(index="media_treino")
    extra = M.volatility_ranking_metrics(vp)

    dm = pd.DataFrame([
        {"comparacao": f"FINAL (HAR-X {conj}) vs {ref}",
         **dict(zip(["dm", "p_valor"], M.diebold_mariano(vp["real"], vp["FINAL"], vp[ref])))}
        for ref in ["HAR", "GARCH", "persistencia"]
    ]).set_index("comparacao")
    return vp, geral, extra, dm


def test_direction(data, sets, algo, conj):
    dp = M.direction_walk_forward(data, sets, "target_up", HOLDOUT_YEARS)
    met = M.direction_metrics(dp)
    final = met.loc[[f"{algo}_{conj}"]].rename(index=lambda i: f"FINAL ({i})")
    return dp, pd.concat([final, met])


def test_buy_sell(data, sets, algo, conj):
    pc = M.direction_walk_forward(data, sets, "target_class", HOLDOUT_YEARS)
    met = M.direction_metrics(pc)[["acuracia_balanceada", "f1_macro"]]
    for c in [c for c in pc.columns if c.endswith("_pred")]:
        met.loc[c[:-5], ["acur_bal_ic95_inf", "acur_bal_ic95_sup"]] = M.metric_ci(pc["real"], pc[c])

    # Teste confirmatório: modelo escolhido vs. o mesmo algoritmo sem notícias
    conf = None
    if conj != "A":
        conf = pd.DataFrame([{"comparacao": f"{algo} {conj} vs {algo} A",
                              **M.delta_metric(pc["real"], pc[f"{algo}_{conj}_pred"], pc[f"{algo}_A_pred"])}]
                            ).set_index("comparacao")

    labels = [-1.0, 0.0, 1.0]
    nomes = ["venda", "manter", "compra"]
    cm = pd.DataFrame(confusion_matrix(pc["real"], pc[f"{algo}_{conj}_pred"], labels=labels),
                      index=[f"real {n}" for n in nomes], columns=[f"prev. {n}" for n in nomes])
    return pc, met, conf, cm


def run_backtest(data, vp, dp, pc, dec):
    a_dir, c_dir = dec.loc["direcao", ["algoritmo", "conjunto"]]
    a_cv, c_cv = dec.loc["compra_venda", ["algoritmo", "conjunto"]]

    idx = vp.index.intersection(dp.index).intersection(pc.index)
    ret_next = np.expm1(data.loc[idx, "target_ret_1d"])
    vol_anual = np.exp(vp.loc[idx, "FINAL"]) * np.sqrt(365)
    tamanho = (VOL_TARGET / vol_anual).clip(upper=1)
    um = pd.Series(1.0, index=idx)
    sinal_dir = (dp.loc[idx, f"{a_dir}_{c_dir}_proba"] > 0.5).astype(float)
    sinal_cv = (pc.loc[idx, f"{a_cv}_{c_cv}_pred"] == 1).astype(float)
    sinal_cv_a = (pc.loc[idx, f"{a_cv}_A_pred"] == 1).astype(float)

    estrategias = {
        "Buy & hold": (um, None),
        "Alvo de volatilidade (HAR-X)": (um, tamanho),
        f"Direção ({a_dir} {c_dir})": (sinal_dir, None),
        f"Compra/venda ({a_cv} {c_cv})": (sinal_cv, None),
        f"Compra/venda ({a_cv} A, sem notícias)": (sinal_cv_a, None),
        f"Compra/venda ({a_cv} {c_cv}) + alvo de vol.": (sinal_cv, tamanho),
    }
    pnls, linhas = {}, []
    for nome, (sinal, tam) in estrategias.items():
        pnl = M.backtest(ret_next, sinal, tam)
        pos = (sinal if tam is None else sinal * tam).clip(0, 1)
        pnls[nome] = pnl
        linhas.append({"estrategia": nome, **M.performance(pnl), "exposicao_media_%": pos.mean() * 100,
                       "trocas_de_posicao": int(pos.diff().abs().gt(0).sum())})
    return pd.DataFrame(linhas).set_index("estrategia"), pd.DataFrame(pnls)


# ----------------------------------------------------------------------------

def plot_equity(pnls, dec, path):
    """Mesma identidade de cor dos outros gráficos: conjunto A em azul, B em laranja."""
    import matplotlib.pyplot as plt
    a_cv, c_cv = dec.loc["compra_venda", ["algoritmo", "conjunto"]]
    a_dir, c_dir = dec.loc["direcao", ["algoritmo", "conjunto"]]
    series = {
        "Buy & hold": ("#8a8a8a", "--"),
        "Alvo de volatilidade (HAR-X)": ("#008a17", "-"),
        f"Direção ({a_dir} {c_dir})": ("#6a4ce2", "-"),
        f"Compra/venda ({a_cv} A, sem notícias)": (COLORS["A"], "-"),
        f"Compra/venda ({a_cv} {c_cv})": (COLORS.get(c_cv, "#ee7fac"), "-"),
    }
    fig, ax = plt.subplots(figsize=(10, 4.6))
    eq = (1 + pnls).cumprod()
    for nome, (cor, ls) in series.items():
        serie = eq[nome]
        ax.plot(serie.index, serie.values, color=cor, ls=ls, lw=1.5 if ls == "--" else 2,
                label=f"{nome}: {serie.iloc[-1] - 1:+.1%}")
    ax.axhline(1, color=GRID, lw=1)
    ax.set_ylabel("patrimônio (base 1 em jan/2025)", fontsize=9, color=TEXT2)
    ax.set_title("Teste final (2025): patrimônio acumulado após custos (retorno no ano na legenda)",
                 loc="left", fontsize=11, color=TEXT)
    ax.legend(frameon=False, fontsize=8.5, ncol=2, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    _style(ax)
    ax.grid(axis="y", color=GRID, lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


def plot_vol(vp, conj, path):
    import matplotlib.pyplot as plt
    anual = lambda s: np.exp(s) * np.sqrt(365) * 100
    fig, ax = plt.subplots(figsize=(10, 3.8))
    ax.plot(vp.index, anual(vp["real"]), color="#8a8a8a", lw=1.5, label="realizada (próximos 7 dias)")
    ax.plot(vp.index, anual(vp["FINAL"]), color=COLORS["A"], lw=2, label=f"HAR-X {conj} (modelo final)")
    ax.plot(vp.index, anual(vp["GARCH"]), color=COLORS["B"], lw=1.5, ls="--", label="GARCH(1,1)-t")
    ax.set_ylabel("volatilidade anualizada (%)", fontsize=9, color=TEXT2)
    ax.set_title("Teste final (2025): volatilidade prevista × realizada", loc="left", fontsize=11, color=TEXT)
    ax.legend(frameon=False, fontsize=8.5, ncol=3, loc="upper center", bbox_to_anchor=(0.5, -0.1))
    _style(ax)
    ax.grid(axis="y", color=GRID, lw=0.8)
    fig.tight_layout()
    fig.savefig(path, dpi=150)
    plt.close(fig)


# ----------------------------------------------------------------------------

def main():
    dec = load_decision()
    df, data, groups = load_modeling_data(DATA_DIR)
    sets = feature_sets(groups)
    print("Decisão da validação:\n", dec.to_string(), "\n")

    vp, vol_met, vol_extra, vol_dm = test_volatility(df, data, sets["volatilidade"], dec.loc["volatilidade", "conjunto"])
    dp, dir_met = test_direction(data, sets["direcao"], *dec.loc["direcao", ["algoritmo", "conjunto"]])
    pc, cv_met, cv_conf, cv_cm = test_buy_sell(data, sets["direcao"], *dec.loc["compra_venda", ["algoritmo", "conjunto"]])
    bt, pnls = run_backtest(data, vp, dp, pc, dec)

    vol_met.to_csv(RESULTS_DIR / "final_vol_metricas.csv")
    vol_extra.assign(vol_media_realizada_pp=vol_extra.attrs["vol_media_realizada_pp"]).to_csv(
        RESULTS_DIR / "final_vol_metricas_extra.csv")
    vol_dm.to_csv(RESULTS_DIR / "final_vol_diebold_mariano.csv")
    dir_met.to_csv(RESULTS_DIR / "final_dir_metricas.csv")
    cv_met.to_csv(RESULTS_DIR / "final_compra_venda_metricas.csv")
    cv_cm.to_csv(RESULTS_DIR / "final_compra_venda_matriz_confusao.csv")
    if cv_conf is not None:
        cv_conf.to_csv(RESULTS_DIR / "final_compra_venda_confirmatorio.csv")
    bt.to_csv(RESULTS_DIR / "final_backtest.csv")
    plot_equity(pnls, dec, RESULTS_DIR / "fig_final_backtest.png")
    plot_vol(vp, dec.loc["volatilidade", "conjunto"], RESULTS_DIR / "fig_final_volatilidade.png")

    with pd.option_context("display.float_format", "{:.4f}".format, "display.width", 170):
        print(f"=== Volatilidade, teste {HOLDOUT_YEARS} ({len(vp)} dias) ===\n", vol_met, "\n\n", vol_dm)
        print(f"\nMétricas de ordenação (vol. média realizada: {vol_extra.attrs['vol_media_realizada_pp']:.1f}% a.a.)\n",
              vol_extra)
        print(f"\n=== Direção, teste {HOLDOUT_YEARS} ({len(dp)} dias) ===\n", dir_met)
        print("\n=== Compra/venda (3 classes) ===\n", cv_met)
        if cv_conf is not None:
            print("\nTeste confirmatório:\n", cv_conf)
        print("\nMatriz de confusão do modelo final:\n", cv_cm)
        print("\n=== Backtest 2025 (descritivo) ===\n", bt)
    print(f"\nResultados salvos em {RESULTS_DIR}")


if __name__ == "__main__":
    main()

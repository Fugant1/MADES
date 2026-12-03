"""
Figuras da apresentação final (apresentação 3).

Gera, em results/, uma figura por slide que precisa de gráfico e ainda não tinha
um pronto (roteiro na seção 17 do apresent_final.md). As figuras têm um painel só,
letra grande e o formato largo do slide. Os números vêm dos CSVs gerados por
news_ablation.py, final_model.py e nested_walk_forward.py; o estudo de eventos é
refeito aqui com o mesmo procedimento do integrated_eda.ipynb (seção 6).

    fig_apres_05_eventos.png       slide 5:  CAR em torno dos choques de tom
    fig_apres_07_walk_forward.png  slide 7:  esquema do walk-forward aninhado
    fig_apres_08_vol_por_ano.png   slide 8:  R² da volatilidade por ano (HAR-X × GARCH)
    fig_apres_09_regime_qlike.png  slide 9:  QLIKE por regime (HAR-X × média do último ano)
    fig_apres_10_vol_vs_direcao.png slide 10: ganho sobre o acaso, risco × direção
    fig_apres_11_noticias.png      slide 11: notícias × A em cada tarefa (pior / igual)
    fig_apres_12_hipotese.png      slide 12: a hipótese do compra/venda com notícias

Uso (a partir de MADES/sources, depois dos três scripts de modelagem):
    python -m modeling.presentation_figures
    python -m modeling.presentation_figures --tema teal   # versão da apresentação 3 (fig_apres3_*.png):
                                                          # paleta teal da apresentação 1, fundo transparente
"""
import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
from matplotlib.lines import Line2D
from matplotlib.ticker import FuncFormatter, MultipleLocator

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modeling.news_ablation import COLORS, TEXT, TEXT2, GRID, DATA_DIR, RESULTS_DIR

BLUE = COLORS["A"]          # modelo sem notícias / HAR-X (a mesma cor de A nas outras figuras)
ORANGE = COLORS["B"]
GRAY = "#9e9e9e"            # referências (GARCH, média do último ano)
LIGHT = "#cfe2f9"           # anos usados para escolher o modelo
WORSE, BORDER, SAME = "#f9c9b0", "#fde3d4", "#eeeeee"
SPAN = "#f3f3f3"            # faixa de fundo ("5 dias antes" no estudo de eventos)
PREFIX = "fig_apres_"
TRANSPARENT = False
DPI = 200


def set_tema(nome):
    """Troca a paleta. 'teal' = identidade visual da apresentação 1 (usada na apresentação 3)."""
    global BLUE, ORANGE, GRAY, LIGHT, WORSE, BORDER, SAME, SPAN, TEXT, TEXT2, GRID, PREFIX, TRANSPARENT
    if nome != "teal":
        return
    BLUE, ORANGE, GRAY = "#1d8c97", "#d2603a", "#a3a9ad"
    LIGHT, SPAN = "#bfe1e4", "#d9eaec"
    WORSE, BORDER, SAME = "#f0bba6", "#f7dccf", "#f6f7f7"
    TEXT, TEXT2, GRID = "#1e2c35", "#55636c", "#c4cacd"
    PREFIX, TRANSPARENT = "fig_apres3_", True
    plt.rcParams["font.family"] = ["Calibri", "DejaVu Sans"]
    plt.rcParams.update({"font.size": 15, "axes.titlesize": 15, "axes.labelsize": 14,
                         "xtick.labelsize": 14, "ytick.labelsize": 14, "legend.fontsize": 14})

plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 12,
                     "xtick.labelsize": 12, "ytick.labelsize": 12, "legend.fontsize": 12})


def br(x, nd=2, sign=False):
    """Número com vírgula decimal (os slides são em português)."""
    s = f"{x:+.{nd}f}" if sign else f"{x:.{nd}f}"
    return s.replace(".", ",").replace("-", "−")


def _style(ax, grid="y"):
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(GRID)
    ax.tick_params(colors=TEXT2)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.8)
    ax.set_axisbelow(True)


def _comma_axis(ax, axis="y", nd=2):
    fmt = FuncFormatter(lambda v, _: br(v, nd))
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def _save(fig, name):
    path = RESULTS_DIR / name.replace("fig_apres_", PREFIX)
    if TRANSPARENT:
        fig.savefig(path, dpi=DPI, bbox_inches="tight", transparent=True)
    else:
        fig.savefig(path, dpi=DPI, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print("  ", path.name)


# ----------------------------------------------------------------------------
# Slide 5: estudo de eventos
# ----------------------------------------------------------------------------

def fig_eventos():
    from modeling.features import build_dataset
    from modeling.event_study import detect_events, abnormal_returns, placebo_test

    # O estudo de eventos só usa as features diárias: não precisa da base horária
    df = pd.read_csv(DATA_DIR / "integrated_dataframe.csv", index_col="Date", parse_dates=True)
    n_clusters = int(pd.read_csv(DATA_DIR / "news_clusters.csv")["cluster"].max())
    data, _ = build_dataset(df, n_clusters)
    r = data["btc_ret_1d"]
    valid = df["news_count"].reindex(data.index) >= 5
    ev = {"pos": detect_events(data["news_tone_z90"], 2.0, "pos", 10, valid),
          "neg": detect_events(data["news_tone_z90"], 2.0, "neg", 10, valid)}

    # mesmos candidatos e sorteios do notebook (1.000 datas falsas, semente 0)
    cand = data.index[valid & data["news_tone_z90"].notna()]
    cand = cand[(cand > cand[0] + pd.Timedelta(days=130)) & (cand < cand[-1] - pd.Timedelta(days=15))]
    p = {(k, w): placebo_test(r, e, cand, window=w, n_iter=1000)[2]
         for k, e in ev.items() for w in [(-5, -1), (1, 5)]}

    fig, ax = plt.subplots(figsize=(11, 5))
    ax.axvspan(-5.4, -0.6, color=SPAN, zorder=0)
    ax.text(-3, 0.97, "5 dias antes", transform=ax.get_xaxis_transform(), ha="center", va="top",
            color=TEXT2, fontsize=12)
    ax.text(5.5, 0.97, "depois do choque", transform=ax.get_xaxis_transform(), ha="center", va="top",
            color=TEXT2, fontsize=12)
    nomes = {"pos": ("choques positivos de tom", BLUE), "neg": ("choques negativos de tom", ORANGE)}
    for k, (nome, cor) in nomes.items():
        ar = abnormal_returns(r, ev[k])
        car = ar.cumsum(axis=1) * 100
        m, se = car.mean(), car.std() / np.sqrt(len(car))
        ax.fill_between(m.index, m - 1.96 * se, m + 1.96 * se, color=cor, alpha=0.12, lw=0)
        ax.plot(m.index, m, color=cor, lw=2.5, marker="o", ms=5, markeredgecolor="white")
        ax.annotate(f"{nome} (n = {len(ar)})", (m.index[-1], m.iloc[-1]), xytext=(8, 0),
                    textcoords="offset points", va="center", color=TEXT, fontsize=12)
        if k == "pos":
            antes = car[-1].mean()
            # p = fração de 1.000 datas sorteadas ao acaso com retorno acumulado tão alto quanto este
            ax.annotate(f"{br(antes, 1, True)}% antes do choque\n(p = {br(p[(k, (-5, -1))], 3)} contra 1.000 datas sorteadas)",
                        (-1, antes), xytext=(-150, 30), textcoords="offset points", color=TEXT, fontsize=12,
                        arrowprops=dict(arrowstyle="-", color=TEXT2, lw=1))
    ax.axvline(-0.5, color=TEXT2, lw=1, ls="--")
    ax.axhline(0, color=TEXT2, lw=0.8)
    ax.set_xlim(-5.5, 10.5)
    ax.set_xticks(range(-5, 11), [br(d, 0, True) if d else "0" for d in range(-5, 11)])
    ax.yaxis.set_major_locator(MultipleLocator(2))
    ax.set_xlabel("dias em relação ao choque de tom (dia 0)", color=TEXT2)
    ax.set_ylabel("retorno anormal acumulado do BTC (%)", color=TEXT2)
    _comma_axis(ax, nd=0)
    _style(ax)
    ax.set_title("Retorno anormal acumulado (CAR) do BTC em torno dos choques de tom das notícias (média e IC 95%)",
                 loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_05_eventos.png")
    print(f"      CAR [−5, −1] positivos = {car_pos_check(r, ev):.2f}% | p (datas sorteadas) = "
          f"{ {f'{k} {w}': round(v, 4) for (k, w), v in p.items()} }")


def car_pos_check(r, ev):
    from modeling.event_study import abnormal_returns
    return abnormal_returns(r, ev["pos"]).loc[:, -5:-1].sum(axis=1).mean() * 100


# ----------------------------------------------------------------------------
# Slide 7: esquema do walk-forward aninhado
# ----------------------------------------------------------------------------

def fig_walk_forward():
    vol = (pd.read_csv(RESULTS_DIR / "nested_por_ano.csv")
           .query("tarefa == 'volatilidade' and modelo == 'recente'")
           .set_index("ano")["vol_media_realizada_pp"])
    anos = list(range(2020, 2026))
    fig, ax = plt.subplots(figsize=(11, 4.6))
    for i, y in enumerate(range(2021, 2026)):
        row = 4 - i
        for x, a in enumerate(anos):
            if a < y:
                ax.add_patch(plt.Rectangle((x + 0.04, row + 0.1), 0.92, 0.8, color=LIGHT, lw=0))
            elif a == y:
                ax.add_patch(plt.Rectangle((x + 0.04, row + 0.1), 0.92, 0.8, color=BLUE, lw=0))
                ax.text(x + 0.5, row + 0.5, f"teste\nvol. {vol[y]:.0f}%", ha="center", va="center",
                        color="white", fontsize=11.5, fontweight="bold")
        n = y - 2020
        ax.text(len(anos) + 0.15, row + 0.5, f"escolha com {n} ano{'s' if n > 1 else ''}", va="center",
                color=TEXT2, fontsize=12)
    ax.set_xlim(0, len(anos) + 1.9)
    ax.set_ylim(0, 5.05)
    ax.set_xticks([x + 0.5 for x in range(len(anos))], anos)
    ax.set_yticks([4 - i + 0.5 for i in range(5)], [f"teste {y}" for y in range(2021, 2026)])
    ax.tick_params(length=0, colors=TEXT)
    ax.spines[:].set_visible(False)
    ax.legend(handles=[Patch(color=LIGHT, label="anos usados para escolher o modelo (com ou sem notícias)"),
                       Patch(color=BLUE, label="ano de teste: o modelo escolhido é avaliado uma única vez "
                                                    "(vol. = volatilidade média do BTC no ano, a.a.)")],
              loc="upper center", bbox_to_anchor=(0.43, -0.1), ncol=1, frameon=False)
    ax.set_title("Walk-forward aninhado: a escolha do modelo é refeita a cada ano, só com o passado",
                 loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_07_walk_forward.png")


# ----------------------------------------------------------------------------
# Slide 8: volatilidade por ano
# ----------------------------------------------------------------------------

def fig_vol_por_ano():
    ano = (pd.read_csv(RESULTS_DIR / "nested_por_ano.csv").query("tarefa == 'volatilidade'")
           .pivot(index="ano", columns="modelo", values="r2_vs_media_recente"))
    tot = pd.read_csv(RESULTS_DIR / "nested_vol_resumo.csv").set_index("modelo")["r2_vs_media_recente"]
    labels = [str(a) for a in ano.index] + ["2021–2025"]
    harx = list(ano["HARX_A"]) + [tot["HARX_A"]]
    garch = list(ano["GARCH"]) + [tot["GARCH"]]
    x = np.arange(len(labels)) + np.array([0] * len(ano) + [0.5])
    w = 0.36
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(x - w / 2 - 0.01, harx, w, color=BLUE, label="HAR-X (modelo final)")
    ax.bar(x + w / 2 + 0.01, garch, w, color=GRAY, label="GARCH(1,1)-t (clássico)")
    for xi, v in zip(x, harx):
        ax.annotate(br(v, 2, True), (xi - w / 2, v), xytext=(0, 5 if v >= 0 else -5), textcoords="offset points",
                    ha="center", va="bottom" if v >= 0 else "top", color=TEXT, fontsize=12, fontweight="bold")
    ax.axhline(0, color=TEXT, lw=1.2)
    ax.axvline(x[len(ano) - 1] + 0.75, color=GRID, lw=1.2)
    ax.set_xticks(x, labels)
    ax.set_xlim(-0.6, x[-1] + 0.65)
    ax.set_ylabel("R² contra a média do último ano", color=TEXT2)
    _comma_axis(ax, nd=1)
    _style(ax)
    h, l = ax.get_legend_handles_labels()
    h.append(Line2D([], [], color=TEXT, lw=1.2))
    l.append("0 = média do último ano")
    ax.legend(h, l, frameon=False, loc="upper right")
    ax.set_ylim(min(min(harx), min(garch)) - 0.05, max(harx) + 0.08)
    ax.set_title("Volatilidade dos próximos 7 dias: R² contra a média do último ano, por ano de teste",
                 loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_08_vol_por_ano.png")


# ----------------------------------------------------------------------------
# Slide 9: QLIKE por regime
# ----------------------------------------------------------------------------

def fig_regime_qlike():
    reg = pd.read_csv(RESULTS_DIR / "regime_vol.csv")
    q = reg.pivot(index="regime", columns="modelo", values="qlike")
    ordem = ["vol alta", "vol baixa", "tendência de alta", "tendência de queda"]
    nomes = {"vol alta": "volatilidade\nalta", "vol baixa": "volatilidade\nbaixa",
             "tendência de alta": "tendência\nde alta", "tendência de queda": "tendência\nde queda"}
    x = np.array([0, 1, 2.5, 3.5])
    w = 0.36
    fig, ax = plt.subplots(figsize=(11, 5))
    ax.bar(x - w / 2 - 0.01, q.loc[ordem, "HARX_A"], w, color=BLUE, label="HAR-X (modelo final)")
    ax.bar(x + w / 2 + 0.01, q.loc[ordem, "recente"], w, color=GRAY, label="média do último ano")
    for xi, reg_ in zip(x, ordem):
        h, m = q.loc[reg_, "HARX_A"], q.loc[reg_, "recente"]
        ax.text(xi - w / 2, h + 0.012, br(h, 3), ha="center", va="bottom", fontsize=12, color=TEXT,
                fontweight="bold" if h < m else "normal")
        ax.text(xi + w / 2, m + 0.012, br(m, 3), ha="center", va="bottom", fontsize=12, color=TEXT,
                fontweight="bold" if m < h else "normal")
    h, m = q.loc["vol alta", "HARX_A"], q.loc["vol alta", "recente"]
    ax.annotate(f"{br((h / m - 1) * 100, 0)}% de erro", (x[0] - w / 2, h + 0.06), xytext=(x[0] - w / 2, m + 0.1),
                ha="center", color=TEXT, fontsize=12.5, fontweight="bold",
                arrowprops=dict(arrowstyle="->", color=TEXT, lw=1.5))
    ax.axvline(1.75, color=GRID, lw=1.2)
    ax.set_xticks(x, [nomes[o] for o in ordem])
    ax.set_ylim(0, max(q.loc[ordem, ["HARX_A", "recente"]].max()) + 0.2)
    ax.set_ylabel("QLIKE (menor = melhor)", color=TEXT2)
    _comma_axis(ax, nd=1)
    _style(ax)
    ax.legend(frameon=False, loc="upper right")
    ax.set_title("Erro da previsão de volatilidade (QLIKE) por regime de mercado, dias de teste 2021–2025",
                 loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_09_regime_qlike.png")


# ----------------------------------------------------------------------------
# Slide 10: risco × direção
# ----------------------------------------------------------------------------

def fig_vol_vs_direcao():
    pa = pd.read_csv(RESULTS_DIR / "nested_por_ano.csv")
    vol = pa.query("tarefa == 'volatilidade' and modelo == 'HARX_A'").set_index("ano")["auc_mediana"] - 0.5
    dire = pa.query("tarefa == 'direcao' and modelo == 'LGBM_A'").set_index("ano")["auc"] - 0.5
    # confere com os resumos (média dos 5 anos)
    vr = pd.read_csv(RESULTS_DIR / "nested_vol_resumo.csv").set_index("modelo").loc["HARX_A", "auc_mediana_media_dos_anos"]
    dr = pd.read_csv(RESULTS_DIR / "nested_dir_resumo.csv").set_index("modelo").loc["LGBM_A", "auc_media_dos_anos"]
    assert abs(vol.mean() - (vr - 0.5)) < 1e-9 and abs(dire.mean() - (dr - 0.5)) < 1e-9

    fig, ax = plt.subplots(figsize=(11, 5))
    rotulos = ["prever o RISCO\n(a semana terá volatilidade\nacima da mediana do ano?)",
               "prever a DIREÇÃO\n(o preço sobe amanhã?)"]
    for i, (s, cor) in enumerate([(vol, BLUE), (dire, GRAY)]):
        ax.barh(i, s.mean(), 0.55, color=cor)
        ax.text(s.mean() + 0.004, i - 0.17, f"{br(s.mean(), 2, True)}", va="center", fontsize=20,
                fontweight="bold", color=TEXT)
        ax.scatter(s.values, [i + 0.36] * len(s), s=46, color="white", edgecolor=TEXT, linewidth=1.3, zorder=3)
    ax.text(vol.mean() * 0.5, 0.5, f"≈ {vol.mean() / dire.mean():.0f}×", ha="center", va="center",
            fontsize=22, fontweight="bold", color=TEXT)
    ax.axvline(0, color=TEXT, lw=1.2)
    ax.set_yticks([0, 1], rotulos)
    ax.tick_params(axis="y", labelcolor=TEXT)
    ax.invert_yaxis()
    ax.set_xlim(-0.01, 0.25)
    ax.set_xlabel("ganho sobre o acaso: AUC − 0,5 (barra = média dos 5 anos; círculos = cada ano de 2021 a 2025)",
                  color=TEXT2)
    _comma_axis(ax, "x", nd=2)
    _style(ax, grid="x")
    ax.tick_params(axis="y", length=0)
    ax.set_title("Mesma métrica, dentro de cada ano de teste: o risco é cerca de 3 vezes mais previsível",
                 loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_10_vol_vs_direcao.png")


# ----------------------------------------------------------------------------
# Slide 11: notícias × A
# ----------------------------------------------------------------------------

def fig_noticias():
    vt = pd.read_csv(RESULTS_DIR / "nested_vol_testes.csv")
    dd = pd.read_csv(RESULTS_DIR / "nested_dir_delta.csv")
    cd = pd.read_csv(RESULTS_DIR / "nested_3classes_delta.csv")

    def cel_vol(perda, s):
        r = vt[(vt["perda"] == perda) & (vt["comparacao"] == f"HARX_{s} vs HARX_A")].iloc[0]
        return ("melhor" if r["melhor"] != "HARX_A" else "pior"), None, r["p_holm"]

    def cel_delta(tab, algo, s):
        r = tab[(tab["algoritmo"] == algo) & (tab["comparacao"] == f"{s} vs A")].iloc[0]
        return ("melhor" if r.iloc[2] > 0 else "pior"), r.iloc[2], r["p_holm"]

    linhas = [("Volatilidade: QLIKE", lambda s: cel_vol("qlike", s)),
              ("Volatilidade: erro quadrático", lambda s: cel_vol("quadratica", s)),
              ("Direção: AUC (LightGBM)", lambda s: cel_delta(dd, "LGBM", s)),
              ("Direção: AUC (logística)", lambda s: cel_delta(dd, "logit", s)),
              ("Compra/venda: acur. bal. (LightGBM)", lambda s: cel_delta(cd, "LGBM", s)),
              ("Compra/venda: acur. bal. (logística)", lambda s: cel_delta(cd, "logit", s))]
    cols = [("B", "B: + notícias diárias"), ("C", "C: + notícias por hora")]

    fig, ax = plt.subplots(figsize=(11, 5.4))
    n_melhor = 0
    for i, (nome, f) in enumerate(linhas):
        y = len(linhas) - 1 - i
        ax.text(-0.05, y + 0.5, nome, ha="right", va="center", fontsize=12.5, color=TEXT)
        for j, (s, _) in enumerate(cols):
            sentido, delta, ph = f(s)
            sig = ph < 0.05
            n_melhor += sentido == "melhor" and sig
            if sig:
                cor, txt = (WORSE, "PIOR") if sentido == "pior" else ("#cde8d8", "MELHOR")
            elif ph < 0.10 and sentido == "pior":
                cor, txt = BORDER, "pior (no limite)"
            else:
                cor, txt = SAME, "igual"
            ax.add_patch(plt.Rectangle((j * 1.02, y + 0.06), 1, 0.88, color=cor, lw=0))
            det = (f"Δ = {br(delta, 3, True)}; " if delta is not None else "") + f"p Holm = {br(ph, 3)}"
            ax.text(j * 1.02 + 0.5, y + 0.6, txt, ha="center", va="center", fontsize=13,
                    fontweight="bold" if sig else "normal", color=TEXT)
            ax.text(j * 1.02 + 0.5, y + 0.3, det, ha="center", va="center", fontsize=10.5, color=TEXT2)
    for j, (_, rot) in enumerate(cols):
        ax.text(j * 1.02 + 0.5, len(linhas) + 0.25, rot, ha="center", va="center", fontsize=12.5,
                fontweight="bold", color=TEXT)
    ax.set_xlim(-1.75, 2.05)
    ax.set_ylim(-0.1, len(linhas) + 0.55)
    ax.axis("off")
    ax.set_title(f"Notícias em relação ao modelo sem notícias (A), walk-forward aninhado 2021–2025: "
                 f"{'nenhum' if n_melhor == 0 else n_melhor} ganho significativo", loc="left", color=TEXT, fontsize=13)
    _save(fig, "fig_apres_11_noticias.png")


# ----------------------------------------------------------------------------
# Slide 12: a hipótese que caiu
# ----------------------------------------------------------------------------

def fig_hipotese():
    val = pd.read_csv(RESULTS_DIR / "ablation_3classes_delta.csv").query("algoritmo == 'LGBM' and comparacao == 'B vs A'").iloc[0]
    fin = pd.read_csv(RESULTS_DIR / "final_compra_venda_confirmatorio.csv").iloc[0]
    nes = pd.read_csv(RESULTS_DIR / "nested_3classes_delta.csv").query("algoritmo == 'PROCESSO'").iloc[0]
    etapas = [("1. Validação 2020–2024", "LightGBM com × sem notícias diárias", val, val["p_holm"], "p Holm"),
              ("2. Teste único em 2025", "o mesmo modelo, em dados novos", fin, fin["p_valor"], "p"),
              ("3. Walk-forward aninhado 2021–2025", "processo que adotou as notícias em 2024 e 2025",
               nes, nes["p_valor"], "p")]
    fig, ax = plt.subplots(figsize=(11, 4.8))
    for i, (titulo, sub, r, p, rot) in enumerate(etapas):
        sig = p < 0.05
        cor = ORANGE if sig else GRAY
        ax.plot([r["ic95_inf"], r["ic95_sup"]], [i, i], color=cor, lw=3, solid_capstyle="round")
        ax.scatter(r["delta"], i, s=150, color=cor, edgecolor="white", linewidth=2.5, zorder=3)
        ptxt = "< 0,001" if p < 0.001 else f"= {br(p, 2)}"
        ax.annotate(f"{br(r['delta'], 3, True)}   ({rot} {ptxt})", (r["ic95_sup"], i), xytext=(12, 0),
                    textcoords="offset points", va="center", fontsize=13, color=TEXT,
                    fontweight="bold" if sig else "normal")
        tr = ax.get_yaxis_transform()
        ax.text(-0.02, i - 0.04, titulo, transform=tr, ha="right", va="bottom", fontsize=12.5, color=TEXT,
                fontweight="bold")
        ax.text(-0.02, i + 0.04, sub, transform=tr, ha="right", va="top", fontsize=11, color=TEXT2)
    ax.axvline(0, color=TEXT, lw=1.2, ls="--")
    ax.text(0.001, 2.62, "sem efeito", color=TEXT2, fontsize=11, ha="left")
    ax.set_yticks([])
    ax.set_ylim(2.75, -0.6)
    ax.set_xlim(-0.055, 0.085)
    ax.set_xlabel("ganho das notícias na acurácia balanceada do compra/manter/venda (IC 95%)", color=TEXT2)
    _comma_axis(ax, "x", nd=2)
    _style(ax, grid="x")
    ax.spines["left"].set_visible(False)
    ax.set_title("A hipótese que caiu: o ganho das notícias some fora da amostra", loc="left", color=TEXT,
                 fontsize=13)
    _save(fig, "fig_apres_12_hipotese.png")


def main():
    parser = argparse.ArgumentParser(description="Figuras da apresentação final")
    parser.add_argument("--tema", choices=["padrao", "teal"], default="padrao",
                        help="teal = paleta da apresentação 1, salva como fig_apres3_*.png")
    set_tema(parser.parse_args().tema)
    print("Figuras da apresentação final ->", RESULTS_DIR)
    fig_walk_forward()
    fig_vol_por_ano()
    fig_regime_qlike()
    fig_vol_vs_direcao()
    fig_noticias()
    fig_hipotese()
    fig_eventos()


if __name__ == "__main__":
    main()

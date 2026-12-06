# Gera artigo/figuras/arquitetura.png:  python artigo/figuras/gerar_arquitetura.py artigo/figuras/arquitetura.png
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

plt.rcParams["font.family"] = "DejaVu Serif"
out = sys.argv[1]
fig, ax = plt.subplots(figsize=(10, 5.0), dpi=200)
ax.set_xlim(0, 100); ax.set_ylim(0, 50); ax.axis("off")
INK = "#333333"

def box(x, y, w, h, text, fc="#ffffff", ls="-", fs=7.6, bold=False):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.2,rounding_size=0.8",
                                fc=fc, ec=INK, lw=0.9, ls=ls))
    ax.text(x + w / 2, y + h / 2, text, ha="center", va="center", fontsize=fs,
            fontweight="bold" if bold else "normal", linespacing=1.25)

def path(points, ls="-", head=True):
    xs, ys = zip(*points)
    if len(points) > 2:
        ax.plot(xs[:-1], ys[:-1], color=INK, lw=0.9, ls=ls)
    ax.annotate("", xy=points[-1], xytext=points[-2],
                arrowprops=dict(arrowstyle="-|>" if head else "-", lw=0.9, color=INK, ls=ls,
                                shrinkA=0, shrinkB=0))

def label(x, y, text, ha="left", fs=6.6):
    ax.text(x, y, text, ha=ha, va="center", fontsize=fs, color="#222222", linespacing=1.2,
            bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none", alpha=0.9))

# serviços (acima)
box(6, 38, 22, 10, "TP1 — classificador\nTF-IDF + rede densa\n25 skills · :8001", fc="#eaf3ea")
box(36, 38, 26, 10, "TP2 — recuperação\nmultilingual-e5-small + ChromaDB\n1939 exercícios de treino · :8002", fc="#eaf0fa")
box(72, 39.5, 26, 7, "Access log do TP2\n(consulta na URL)", fc="#fbeeee", ls="--", fs=7.0)
path([(62, 43), (72, 43)], ls="--")

# moldura do integrador
ax.add_patch(FancyBboxPatch((14, 10.5), 85, 21.5, boxstyle="round,pad=0.3,rounding_size=1.2",
                            fc="#f4f6fa", ec="#7a869a", lw=0.9))
ax.text(97.5, 30.2, "Integrador TP3 (processo local, CLI)", ha="right", fontsize=7.8,
        fontweight="bold", color="#3d4a5c")

# usuário
box(0.5, 16.5, 10.5, 10, "Usuário\n(consulta\nem texto)", fc="#fff8e6")

# pipeline
W, Y, H = 15, 16.5, 10
xs = [16.5, 33.5, 50.5, 67.5, 84]
txt = ["Recuperação\nhíbrida\nk=5 · τ=0,50\nα=0,7",
       "Resposta por\ntemplate\ncitações\n[E1]..[E3]",
       "Verificação\nprogramática\nde citações",
       "Política de\ndecisão",
       "Registro +\nobservabilidade"]
for x, t in zip(xs, txt):
    box(x, Y, W, H, t)
for a, b in zip(xs[:-1], xs[1:]):
    path([(a + W, Y + H / 2), (b, Y + H / 2)])
path([(11, Y + H / 2 + 2), (xs[0], Y + H / 2 + 2)])
label(11.3, Y + H / 2 + 3.6, "consulta", fs=6.4)

# chamadas aos serviços (vertical)
path([(19.5, 26.5), (14.5, 38)]);  label(9.0, 33.0, "POST /predict\n{enunciado}", ha="center")
path([(19.5, 38), (24.5, 26.5)]);  label(27.5, 35.0, "skills +\nconfiança", ha="center")
path([(28.5, 26.5), (42, 38)]);    label(41.0, 35.0, "GET /search\n?q=&k=5", ha="center")
path([(52, 38), (31.5, 26.5)], ls="-"); label(53.5, 33.0, "ids, títulos,\nsimilaridade,\nskills, trechos", ha="left")

# saída ao usuário (por baixo do pipeline)
path([(75, Y), (75, 12.5), (5.75, 12.5), (5.75, Y)])
label(40, 13.9, "skills, evidências, resposta citada ou abstenção/esclarecimento + request_id", ha="center")

# destinos persistidos
box(56, 1, 20, 7, "Logs JSON (stderr / LOG_FILE)\nsem a consulta", fc="#f7f7f7", ls="--", fs=6.9)
box(79, 1, 20, 7, "registros.jsonl\n(com a consulta exata)", fc="#f7f7f7", ls="--", fs=6.9)
path([(87, Y), (87, 11), (66, 11), (66, 8)], ls="--")
path([(91.5, Y), (91.5, 8)], ls="--")

fig.savefig(out, bbox_inches="tight", facecolor="white")

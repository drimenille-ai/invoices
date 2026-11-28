#!/usr/bin/env python3
"""Gera o Guia Rápido do Comercial (HTML para impressão) a partir dos roteiros.

Uso: python3 _gerar_guia_rapido.py <pasta treinamento-imigracao> <saida.html>
Mesmo conteúdo dos roteiros, sem resumir: triagem, prazo, taxas, riscos e "Diga / Não diga".
"""
import html
import re
import sys
from pathlib import Path

import markdown

ROOT, SAIDA = Path(sys.argv[1]), Path(sys.argv[2])
TRILHAS = [
    (1, "Status de não-imigrante dentro dos EUA", "trilha-01-status-nao-imigrante"),
    (2, "Visto T e Visto U", "trilha-02-vistos-t-e-u"),
    (3, "VAWA e SIJS", "trilha-03-vawa-e-sijs"),
    (4, "Green card familiar, casamento e K-1", "trilha-04-green-card-familiar"),
    (5, "EB-1A e EB-2 NIW", "trilha-05-eb1a-e-eb2-niw"),
    (6, "EB-3, O-1, L-1 e E-2", "trilha-06-eb3-o1-l1-e2"),
    (7, "Cidadania, divórcio e traduções", "trilha-07-cidadania-divorcio-traducoes"),
    (8, "Fora do escopo do PM e referrals", "trilha-08-fora-do-escopo-e-referrals"),
]
CHAVE = ["extens", "mudança de status", "visto t", "visto u", "divórcio", "niw", "eb-1a", "eb-3"]
BLOCOS = [("Critérios", "Triagem: quem pode"), ("Mapa", "Triagem: órgão e encaminhamento"),
          ("Checklist de triagem", "Perguntas de triagem"), ("Ficha de triagem", "Ficha de triagem"),
          ("Tempo", "Prazo"), ("Taxas", "Taxas"), ("Riscos", "Riscos para comunicar"),
          ("Para o Comercial", "Diga / Não diga")]
TAGS = [
    (r"\[(CONFIRMADO[^\]]*)\]", "ok"), (r"\[(REGRA OFICIAL[^\]]*)\]", "pm"),
    (r"\[(PRÁTICA DE MERCADO[^\]]*)\]", "mk"), (r"\[(FONTE DIFERENTE DO PM[^\]]*)\]", "src"),
    (r"\[(LEVAR AO ADVOGADO[^\]]*)\]", "adv"), (r"\[(PREENCHER[^\]]*)\]", "fill"), (r"\[(CONFERIR[^\]]*)\]", "chk"),
]


def limpa(t):
    t = re.sub(r"\bvídeos\b", "módulos", t); t = re.sub(r"\bvídeo\b", "módulo", t)
    t = re.sub(r"\bVídeos\b", "Módulos", t); t = re.sub(r"\bVídeo\b", "Módulo", t)
    t = re.sub(r"\[PREENCHER: consultar egov\.uscis\.gov/processing-times\.[^\]]*\]", "[PREENCHER: egov.uscis.gov/processing-times]", t)
    return t


def md(text):
    text = re.sub(r"^([^|\n].*)\n(\|)", r"\1\n\n\2", text, flags=re.M)
    h = markdown.markdown(text, extensions=["tables", "sane_lists"])
    for pat, cls in TAGS:
        h = re.sub(pat, lambda m: f'<span class="tag {cls}">{m.group(1)}</span>', h)
    return h


def secoes(t):
    out = {}
    for p in re.split(r"^### ", t.split("## Material de apoio", 1)[-1], flags=re.M)[1:]:
        tit, _, corpo = p.partition("\n")
        out[tit.strip()] = corpo.strip()
    return out


def em_uma_frase(t):
    rot = re.search(r"^## Roteiro.*?$(.*?)^## Material de apoio", t, flags=re.M | re.S)
    for tit, corpo in re.findall(r"^### \[[^\]]*\]\s*(.+?)\s*$\n(.*?)(?=^### |\Z)", rot.group(1) if rot else "", flags=re.M | re.S):
        if tit.lower().startswith("abertura"):
            continue
        f = re.search(r"\*\*Fala:\*\*\s*(.*?)(?=\n\*\*Na tela|\Z)", corpo, flags=re.S)
        if f:
            frases = re.split(r"(?<=[.!?])\s+", f.group(1).strip().strip('"“”'))
            return " ".join(frases[:2])
    return ""


procs = []
for n, nome, pasta in TRILHAS:
    for f in sorted((ROOT / pasta).glob("video-*.md"), key=lambda p: [int(x) for x in re.findall(r"\d+", p.stem)[:2]]):
        t = f.read_text()
        mm = re.match(r"V[íi]deo\s+([\d.]+)\s*[—–-]\s*(.+)", re.search(r"^# (.+)$", t, flags=re.M).group(1))
        procs.append({"trilha": n, "num": mm.group(1), "titulo": mm.group(2), "t": t,
                      "key": any(k in mm.group(2).lower() for k in CHAVE), "id": "p" + mm.group(1).replace(".", "-")})

corpo = []
for n, nome, _ in TRILHAS:
    for p in [x for x in procs if x["trilha"] == n]:
        sx = secoes(p["t"]); partes = []
        for chave, rotulo in BLOCOS:
            for tit, c in sx.items():
                if tit.startswith(chave):
                    if chave == "Taxas":
                        c = "\n".join(l for l in c.split("\n") if not l.startswith(">") and not l.startswith("[FONTE DIFERENTE"))
                    partes.append(f'<div class="blk"><h3>{rotulo}</h3>{md(limpa(c))}</div>')
                    break
        corpo.append(f'<section class="proc" id="{p["id"]}"><div class="phead"><span class="pnum">{p["num"]}</span>'
                     f'<span class="ptr">Trilha {n} · {html.escape(nome)}</span>{"<span class=keyb>Processo-chave</span>" if p["key"] else ""}</div>'
                     f'<h2>{html.escape(p["titulo"])}</h2><p class="frase">{md(limpa(em_uma_frase(p["t"])))}</p>'
                     f'<div class="cols">{"".join(partes)}</div></section>')

sumario = "".join(f'<li><b>Trilha {n}</b> · {html.escape(nome)}<ul>' + "".join(
    f'<li><a href="#{p["id"]}">{p["num"]} · {html.escape(p["titulo"])}</a>{" <span class=keyb>chave</span>" if p["key"] else ""}</li>'
    for p in procs if p["trilha"] == n) + "</ul></li>" for n, nome, _ in TRILHAS)

CSS = """
@page{size:Letter;margin:13mm 12mm 15mm}
*{box-sizing:border-box}
body{font-family:Inter,"DejaVu Sans",Arial,sans-serif;font-size:8.6pt;line-height:1.38;color:#161514;margin:0}
h1,h2,h3{font-family:"Inter Display",Inter,Arial,sans-serif;line-height:1.15;color:#111}
a{color:inherit;text-decoration:none}
.capa{border-top:10px solid #151413;padding-top:6mm}
.capa .marca{font-weight:800;font-size:10pt}.capa .marca b{color:#8a6200}
.capa .bloco{background:#f2b005;padding:9mm 10mm;margin:8mm 0 5mm}
.capa h1{font-size:30pt;margin:0 0 2mm;font-weight:900;letter-spacing:-.02em}
.capa .bloco p{font-size:11pt;margin:0}
.aviso{border-left:4px solid #f2b005;background:#f6f3ee;padding:2.5mm 4mm;margin:3mm 0}
.reminder{background:#f2b005;padding:2.5mm 4mm;font-weight:600;margin:3mm 0}
.sum{columns:2;column-gap:8mm;font-size:8.6pt}
.sum ul{list-style:none;padding-left:0;margin:0}.sum>ul>li{break-inside:avoid;margin-bottom:2.5mm}
.sum ul ul{padding-left:3mm}
.proc{page-break-before:always}
.phead{display:flex;gap:3mm;align-items:center;border-top:5px solid #151413;padding-top:2mm;font-size:8.4pt}
.pnum{font-weight:900;font-size:13pt}.ptr{color:#555}
.keyb{background:#f2b005;color:#151413;font-weight:700;font-size:7.4pt;padding:.3mm 2mm;border-radius:1.5mm}
.proc h2{font-size:15pt;margin:1.5mm 0 1mm}
.frase{background:#f6f3ee;padding:1.5mm 3mm;margin:0 0 2mm}.frase p{margin:0}
.cols{column-count:2;column-gap:6mm;column-rule:.5pt solid #ddd5c8}
.blk{margin-bottom:2.5mm}
.blk h3{font-size:9.6pt;margin:0 0 1mm;padding-top:1mm;border-top:1.4pt solid #151413;break-after:avoid}
p{margin:1mm 0}ul,ol{margin:1mm 0;padding-left:4mm}li{margin:.5mm 0}
table{border-collapse:collapse;width:100%;font-size:7.8pt;margin:1mm 0}
tr{break-inside:avoid}
th,td{text-align:left;vertical-align:top;padding:1mm 1.3mm;border-bottom:.5pt solid #d9d3c9}
th{border-bottom:1.2pt solid #151413}
blockquote{margin:1mm 0;border-left:3px solid #f2b005;padding-left:2mm}
.tag{font-size:6.8pt;font-weight:700;padding:0 1mm;border-radius:.8mm}
.tag.pm,.tag.ok{color:#0b5c3b;background:#e3f4ea}.tag.chk{color:#8a4b00;background:#fff1d6}
.tag.src{color:#234e8c;background:#e6eefb}.tag.adv{color:#9b1c1c;background:#fde8e8}
.tag.mk{color:#5b4a8a;background:#efeafb}.tag.fill{color:#8a4b00;background:#fff1d6;border:.4pt dashed #8a4b00}
"""

doc = f"""<!doctype html><html lang="pt-BR"><head><meta charset="utf-8"><title>Guia Rápido do Comercial · Total Help</title><style>{CSS}</style></head><body>
<section class="capa"><div class="marca">TOTAL HELP <b>· Immigration Support</b></div>
<div class="bloco"><h1>Guia Rápido do Comercial</h1><p>Para consultar durante o atendimento: triagem, prazo, taxas, riscos e o que dizer em cada processo.</p></div>
<p class="reminder">⚠️ Os valores das taxas de imigração e da taxa SEVIS podem ser alterados sem aviso prévio. Antes de informar o cliente ou enviar qualquer pagamento, confirme o valor atual no site oficial do USCIS (Formulário G-1055 – Fee Schedule) e, no caso da SEVIS, no site oficial do SEVP/ICE. Desde 28/10/2025, o USCIS só aceita pagamento eletrônico (cartão ou débito em conta pelo G-1650); pagamento em papel só com isenção (G-1651).</p>
<div class="aviso"><strong>Versão 1 · 28/11/2026 · uso interno, não é aconselhamento jurídico.</strong> Conteúdo do USCIS Policy Manual ainda não conferido na fonte, com verificação parcial feita em 28/11/2026. Itens <span class="tag chk">CONFERIR NO PM</span> devem ser validados antes de passar ao cliente. Prazo é estimativa, nunca promessa. Diante de dúvida estratégica: <em>"vou levar ao advogado e retorno"</em>. A explicação completa de cada processo está no Manual do Comercial.</div>
<div class="sum"><ul>{sumario}</ul></div></section>
{"".join(corpo)}
</body></html>"""
SAIDA.write_text(doc)
print("processos:", len(procs))

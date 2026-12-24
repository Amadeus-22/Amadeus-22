#!/usr/bin/env python3
"""Gráfico de pull requests aceitos upstream, por organização.

O README dizia "54 pull requests merged" à mão e ficava velho a cada PR aceito.
Este script pergunta à API de busca do GitHub, agrupa por dono do repositório e
desenha as barras nos dois temas, desktop e celular. Também grava
assets/oss.json, a lista completa que a página interativa do portfólio
(amadeus-22.github.io/portfolio/open-source/) lê: uma fonte só para os dois. O workflow
.github/workflows/contribuicoes.yml roda isto a cada hora e só faz commit quando o
gráfico muda: não há data no SVG justamente para não gerar commit à toa.

Uso: GH_TOKEN=... python3 scripts/contribuicoes.py
Só biblioteca padrão; sem token a API funciona, mas com limite bem menor.
"""
import json, os, pathlib, sys, urllib.parse, urllib.request
from collections import Counter

OUT = pathlib.Path(__file__).resolve().parent.parent / 'assets'
MONO = "Consolas, 'DejaVu Sans Mono', 'Courier New', monospace"
AUTOR = "Amadeus-22"

# Donos que não contam como contribuição upstream: as minhas próprias contas e
# o trabalho do dia a dia (o TIIX tem centenas de PRs internos, que não são
# open source).
EXCLUIR = ["Amadeus-22", "NER-ELOHIM", "AM-TIIX", "asllanmaciel"]

# Nome de exibição e área (o filtro da página interativa) por dono. Um dono que
# não está aqui aparece com o login do GitHub na área "other", então uma
# organização nova entra sozinha no gráfico.
ORGS = {
    "QuantConnect":     ("QuantConnect", "markets"),
    "binance":          ("Binance", "markets"),
    "ccxt":             ("ccxt", "markets"),
    "freqtrade":        ("freqtrade", "markets"),
    "klever-io":        ("Klever", "blockchain"),
    "michaelhly":       ("Solana", "blockchain"),
    "ethstaker":        ("ethstaker", "blockchain"),
    "linuxmint":        ("Linux Mint", "infra"),
    "grafana":          ("Grafana", "infra"),
    "terracodeiac":     ("TerraCode", "infra"),
    "canonical":        ("Canonical", "infra"),
    "google":           ("Google OSV", "security"),
    "crowdsecurity":    ("CrowdSec", "security"),
    "projectdiscovery": ("ProjectDiscovery", "security"),
    "akaunting":        ("Akaunting", "other"),
}

TEMAS = {
    "dark":  dict(bg="#0b0f16", titulo="#eef4fb", corpo="#a8bcd2", fraco="#8ea3bb",
                  linha="#39506b", trilho="#141c27", acento="#ff3b30"),
    "light": dict(bg="#eef1f5", titulo="#111820", corpo="#33414f", fraco="#4a5a6b",
                  linha="#8fa2bb", trilho="#dfe4ec", acento="#c1121f"),
}


def buscar():
    q = f"is:pr is:merged author:{AUTOR} " + " ".join(f"-user:{u}" for u in EXCLUIR)
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    prs, pagina = [], 1
    while True:
        url = "https://api.github.com/search/issues?" + urllib.parse.urlencode(
            {"q": q, "per_page": 100, "page": pagina})
        req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            dados = json.load(r)
        if dados.get("incomplete_results"):
            sys.exit("a busca do GitHub voltou incompleta; nada foi alterado")
        for it in dados["items"]:
            dono, repo = it["repository_url"].split("/")[-2:]
            nome, area = ORGS.get(dono, (dono, "other"))
            prs.append({"org": nome, "area": area, "repo": f"{dono}/{repo}", "title": it["title"],
                        "url": it["html_url"], "merged": (it["pull_request"].get("merged_at") or "")[:10]})
        if pagina * 100 >= dados["total_count"] or not dados["items"]:
            break
        pagina += 1
    return sorted(prs, key=lambda p: p["merged"], reverse=True)


def esc(t):
    return t.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def svg(linhas, total, tema, movel):
    T = TEMAS[tema]
    if movel:
        w, fn, fh, rh, col_nome, top = 560, 22, 24, 40, 230, 130
    else:
        w, fn, fh, rh, col_nome, top = 1280, 26, 30, 46, 330, 132
    m = 36
    col_num = 70
    bx, bw = m + col_nome, w - 2 * m - col_nome - col_num
    h = top + rh * len(linhas) + 40
    maior = max(n for _, n in linhas)
    orgs = len(linhas)
    desc = "; ".join(f"{nome} {n}" for nome, n in linhas)
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" role="img" aria-labelledby="t">',
         f'  <title id="t">{total} pull requests merged upstream across {orgs} organizations: {esc(desc)}</title>',
         f'''  <defs>
    <linearGradient id="r" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{T['acento']}" stop-opacity="0.25"/>
      <stop offset="0.5" stop-color="{T['acento']}"/>
      <stop offset="1" stop-color="{T['acento']}" stop-opacity="0.25"/>
    </linearGradient>
    <linearGradient id="b" x1="0" y1="0" x2="1" y2="0">
      <stop offset="0" stop-color="{T['acento']}" stop-opacity="0.55"/>
      <stop offset="1" stop-color="{T['acento']}"/>
    </linearGradient>
  </defs>''',
         f'  <rect width="{w}" height="{h}" fill="{T["bg"]}"/>',
         f'  <rect x="0" y="0" width="{w}" height="3" fill="url(#r)"/>',
         f'''  <g stroke="{T['acento']}" stroke-width="2.2" fill="none" opacity="0.9">
    <path d="M10 32 L10 10 L32 10"/><path d="M{w-32} 10 L{w-10} 10 L{w-10} 32"/>
    <path d="M10 {h-32} L10 {h-10} L32 {h-10}"/><path d="M{w-32} {h-10} L{w-10} {h-10} L{w-10} {h-32}"/>
  </g>''',
         f'  <text x="{m}" y="{m+fh+8}" font-family="{MONO}" font-size="{fh+14}" font-weight="700" fill="{T["acento"]}">{total}</text>',
         f'  <text x="{m + (len(str(total)) * (fh+14) * 0.62) + 16}" y="{m+fh+2}" font-family="{MONO}" font-size="{fh-6}" font-weight="700" fill="{T["titulo"]}" letter-spacing="1.5">PULL REQUESTS MERGED UPSTREAM</text>',
         f'  <text x="{m + (len(str(total)) * (fh+14) * 0.62) + 16}" y="{m+fh+30}" font-family="{MONO}" font-size="{fn-6}" fill="{T["fraco"]}">{orgs} organizations · updated automatically</text>',
         f'  <line x1="{m}" y1="{top-24}" x2="{w-m}" y2="{top-24}" stroke="{T["linha"]}" stroke-width="1.4" opacity="0.8"/>']
    for i, (nome, n) in enumerate(linhas):
        y = top + i * rh
        larg = max(6, round(bw * n / maior))
        p.append(f'  <text x="{m}" y="{y+fn-2}" font-family="{MONO}" font-size="{fn}" fill="{T["corpo"]}">{esc(nome)}</text>')
        p.append(f'  <rect x="{bx}" y="{y+2}" width="{bw}" height="{fn}" rx="3" fill="{T["trilho"]}"/>')
        p.append(f'  <rect x="{bx}" y="{y+2}" width="{larg}" height="{fn}" rx="3" fill="url(#b)"/>')
        p.append(f'  <text x="{w-m}" y="{y+fn-2}" text-anchor="end" font-family="{MONO}" font-size="{fn}" font-weight="700" fill="{T["titulo"]}">{n}</text>')
    p.append("</svg>\n")
    return "\n".join(p)


def main():
    prs = buscar()
    if not prs:
        sys.exit("nenhum PR encontrado; nada foi alterado")
    (OUT / "oss.json").write_text(json.dumps(prs, ensure_ascii=False, indent=1) + "\n")
    por_nome = Counter(p["org"] for p in prs)
    linhas = sorted(por_nome.items(), key=lambda kv: (-kv[1], kv[0].lower()))
    total = sum(por_nome.values())
    for tema, suf in (("dark", ""), ("light", "-light")):
        (OUT / f"oss-chart{suf}.svg").write_text(svg(linhas, total, tema, False))
        (OUT / f"oss-chart-m{suf}.svg").write_text(svg(linhas, total, tema, True))
    print(f"{total} PRs em {len(linhas)} organizações")
    for nome, n in linhas:
        print(f"  {n:3d}  {nome}")


if __name__ == "__main__":
    main()

import argparse
import sys

from .core import auditar, demo_relatorio, imprimir, Relatorio, auditar_compose, auditar_terraform
from .server import servir

CORES = {"critica": "#c0392b", "alta": "#e07b39", "media": "#d9a441", "baixa": "#7a9a4d"}
COMODOS = ["Rede", "Dados", "Identidade", "Computação", "Segredos", "Governança"]


def grafico_svg(rel):
    """Planta em SVG: cômodos coloridos pelo nº de achados + pontuação."""
    r = rel.resumo()
    partes = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="820" height="460" viewBox="0 0 820 460">',
        '<rect width="820" height="460" fill="#f8f2de"/>',
        f'<text x="36" y="46" font-family="Georgia,serif" font-size="25" fill="#2e2a1e">'
        f'ARA 729 Auditor de Infra — pontuação {r["pontuacao"]}/100, {r["total_achados"]} achados</text>',
    ]
    pior = {}
    ordem = {"critica": 4, "alta": 3, "media": 2, "baixa": 1}
    for a in rel.achados:
        if ordem[a.severidade] > ordem.get(pior.get(a.comodo, "baixa"), 0) or a.comodo not in pior:
            pior[a.comodo] = a.severidade
    fundo = {"critica": "#e58f7d", "alta": "#f0b49a", "media": "#f5cf9a",
             "baixa": "#f2e4b8", None: "#dce8cf"}
    for i, comodo in enumerate(COMODOS):
        x = 36 + (i % 3) * 256
        y = 76 + (i // 3) * 158
        n = r["por_comodo"].get(comodo, 0)
        partes.append(f'<rect x="{x}" y="{y}" width="248" height="150" fill="{fundo[pior.get(comodo)]}" '
                      f'stroke="#2e2a1e" stroke-width="5"/>')
        partes.append(f'<text x="{x + 18}" y="{y + 38}" font-family="Georgia,serif" font-size="19" '
                      f'fill="#2e2a1e">{comodo.upper()}</text>')
        partes.append(f'<text x="{x + 18}" y="{y + 96}" font-family="Georgia,serif" font-size="44" '
                      f'fill="#2e2a1e">{n}</text>')
        partes.append(f'<text x="{x + 18}" y="{y + 124}" font-family="Georgia,serif" font-size="15" '
                      f'fill="#57503a">{"achado(s)" if n else "sem achados"}</text>')
    sev = r["por_severidade"]
    partes.append(f'<text x="36" y="434" font-family="Georgia,serif" font-size="16" fill="#57503a">'
                  f'crítica {sev["critica"]} · alta {sev["alta"]} · média {sev["media"]} · '
                  f'baixa {sev["baixa"]} · {r["recursos"]} recursos inspecionados</text>')
    partes.append("</svg>")
    return "\n".join(partes) + "\n"


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    if argv and argv[0] in ("--version", "version"):
        print("ara729 1.0.0")
        return 0
    parser = argparse.ArgumentParser(
        prog="ara729",
        description="ARA 729 Auditor de Infra — IaC revisada cômodo a cômodo (local e privado)")
    sub = parser.add_subparsers(dest="comando")
    sub.add_parser("demo", help="auditoria fixa determinística (offline)")
    p_grafico = sub.add_parser("grafico", help="SVG da planta (padrão: stdout)")
    p_grafico.add_argument("arquivo", nargs="?")
    p_serve = sub.add_parser("serve", help="interface web em 127.0.0.1")
    p_serve.add_argument("--porta", type=int, default=7290)
    p_auditar = sub.add_parser("auditar", help="audita arquivos .tf/.yml (sai 1 se houver crítica/alta)")
    p_auditar.add_argument("arquivos", nargs="+")
    args = parser.parse_args(argv)
    if args.comando == "demo":
        print("ARA 729 Auditor de Infra — demo (main.tf + docker-compose fictícios fixos)")
        print(imprimir(demo_relatorio()), end="")
        return 0
    if args.comando == "grafico":
        svg = grafico_svg(demo_relatorio())
        if args.arquivo:
            with open(args.arquivo, "w", encoding="utf-8") as f:
                f.write(svg)
            print(f"gráfico escrito em {args.arquivo}")
        else:
            print(svg, end="")
        return 0
    if args.comando == "serve":
        servir(args.porta)
        return 0
    if args.comando == "auditar":
        rel = Relatorio()
        for caminho in args.arquivos:
            try:
                with open(caminho, encoding="utf-8") as f:
                    texto = f.read()
            except OSError as e:
                print(f"erro: {e}", file=sys.stderr)
                return 1
            if caminho.endswith((".yml", ".yaml")):
                auditar_compose(texto, rel)
            else:
                auditar_terraform(texto, rel)
        print(imprimir(rel), end="")
        graves = any(a.severidade in ("critica", "alta") for a in rel.achados)
        return 1 if graves else 0
    parser.print_help()
    return 0

"""Núcleo do ARA 729 Auditor de Infra: revisa IaC (Terraform e
docker-compose) cômodo a cômodo, só com regras locais determinísticas.
Segredos encontrados são sempre mascarados na evidência."""
import re
from dataclasses import dataclass, field

PESOS = {"critica": 25, "alta": 15, "media": 8, "baixa": 3}
PORTAS_SENSIVEIS = {22, 3389, 5432, 3306, 27017, 6379, 9200, 2375}

COMODO_POR_TIPO = [
    (("security_group", "vpc", "subnet", "route", "network", "firewall", "ingress"), "Rede"),
    (("s3", "bucket", "rds", "db", "database", "elasticache", "storage", "volume", "ebs"), "Dados"),
    (("iam", "role", "policy", "user", "group"), "Identidade"),
    (("instance", "launch", "ecs", "eks", "lambda", "container", "service"), "Computação"),
]


def comodo_de(tipo):
    t = tipo.lower()
    for chaves, comodo in COMODO_POR_TIPO:
        if any(c in t for c in chaves):
            return comodo
    return "Governança"


@dataclass
class Achado:
    regra: str
    severidade: str
    comodo: str
    recurso: str
    linha: int
    evidencia: str
    mensagem: str
    correcao: str

    def dict(self):
        return vars(self).copy()


@dataclass
class Relatorio:
    achados: list = field(default_factory=list)
    recursos: int = 0

    @property
    def pontuacao(self):
        return max(0, 100 - sum(PESOS[a.severidade] for a in self.achados))

    def resumo(self):
        por_sev = {s: 0 for s in PESOS}
        por_comodo = {}
        for a in self.achados:
            por_sev[a.severidade] += 1
            por_comodo[a.comodo] = por_comodo.get(a.comodo, 0) + 1
        return {"pontuacao": self.pontuacao, "recursos": self.recursos,
                "total_achados": len(self.achados),
                "por_severidade": por_sev, "por_comodo": por_comodo,
                "achados": [a.dict() for a in self.achados]}


def mascarar(texto):
    """Mascara o valor de atribuições sensíveis na evidência."""
    return re.sub(r'((?:password|senha|secret|token|api[_-]?key)\s*[:=]\s*["\']?)([^"\'\s,}]+)',
                  r"\1***", texto, flags=re.I)


def _blocos_terraform(texto):
    """Extrai blocos resource "tipo" "nome" { ... } com casamento de chaves."""
    blocos = []
    for m in re.finditer(r'resource\s+"([^"]+)"\s+"([^"]+)"\s*\{', texto):
        nivel, i = 1, m.end()
        while i < len(texto) and nivel:
            if texto[i] == "{":
                nivel += 1
            elif texto[i] == "}":
                nivel -= 1
            i += 1
        blocos.append((m.group(1), m.group(2), texto[m.start():i],
                       texto.count("\n", 0, m.start()) + 1))
    return blocos


def _linha_de(texto, trecho, base=1):
    pos = texto.find(trecho)
    return base + (texto.count("\n", 0, pos) if pos >= 0 else 0)


def auditar_terraform(texto, rel=None):
    rel = rel or Relatorio()
    blocos = _blocos_terraform(texto)
    rel.recursos += len(blocos)
    for tipo, nome, corpo, linha0 in blocos:
        recurso = f"{tipo}.{nome}"
        comodo = comodo_de(tipo)
        def add(regra, sev, trecho, msg, corr, comodo_=None):
            rel.achados.append(Achado(regra, sev, comodo_ or comodo, recurso,
                                      _linha_de(corpo, trecho, linha0),
                                      mascarar(trecho.strip()[:110]), msg, corr))
        # Rede aberta para o mundo
        if "0.0.0.0/0" in corpo or "::/0" in corpo:
            portas = {int(p) for p in re.findall(r"(?:from_port|port)\s*=\s*(\d+)", corpo)}
            sensiveis = portas & PORTAS_SENSIVEIS
            if sensiveis:
                add("rede-aberta-sensivel", "critica", "0.0.0.0/0",
                    f"Porta sensível {sorted(sensiveis)} aberta para 0.0.0.0/0 (internet inteira).",
                    "Restrinja o CIDR à sua rede/VPN ou use bastion/SSM.", "Rede")
            else:
                add("rede-aberta", "alta", "0.0.0.0/0",
                    "Regra de entrada aberta para 0.0.0.0/0.",
                    "Restrinja o CIDR ao menor conjunto possível.", "Rede")
        if re.search(r'acl\s*=\s*"public', corpo):
            add("bucket-publico", "alta", re.search(r'acl\s*=\s*"[^"]*"', corpo).group(0),
                "Bucket com ACL pública: qualquer pessoa lê os objetos.",
                "Use acl privada + Block Public Access.", "Dados")
        if re.search(r"(?:storage_)?encrypted\s*=\s*false", corpo):
            add("sem-criptografia", "alta", re.search(r"(?:storage_)?encrypted\s*=\s*false", corpo).group(0),
                "Armazenamento sem criptografia em repouso.",
                "Ative encrypted = true com KMS.", "Dados")
        if re.search(r'publicly_accessible\s*=\s*true', corpo):
            add("banco-publico", "alta", "publicly_accessible = true",
                "Banco acessível publicamente pela internet.",
                "Mova para sub-rede privada (publicly_accessible = false).", "Dados")
        if re.search(r'associate_public_ip_address\s*=\s*true', corpo):
            add("ip-publico", "media", "associate_public_ip_address = true",
                "Instância com IP público direto.",
                "Prefira balanceador/NAT e sub-rede privada.", "Rede")
        if re.search(r'"?Action"?\s*[:=]\s*"\*"', corpo) or re.search(r'actions?\s*=\s*\[\s*"\*"\s*\]', corpo):
            add("iam-curinga", "critica", 'Action = "*"',
                "Política IAM com Action curinga (*): permissão total.",
                "Liste só as ações necessárias, com Resource específico.", "Identidade")
        segredo = re.search(r'(password|senha|secret|token)\s*=\s*"([^"$][^"]*)"', corpo, re.I)
        if segredo and "var." not in segredo.group(0):
            add("segredo-no-codigo", "critica", segredo.group(0),
                "Segredo escrito literalmente no IaC (vai parar no Git e no state).",
                "Use variável sensível/secret manager, nunca literal.", "Segredos")
        if re.search(r'backup_retention_period\s*=\s*0\b', corpo):
            add("sem-backup", "media", "backup_retention_period = 0",
                "Backup automático desligado (retenção 0).",
                "Defina retenção de pelo menos 7 dias.", "Dados")
        if re.search(r'deletion_protection\s*=\s*false', corpo):
            add("sem-protecao-exclusao", "media", "deletion_protection = false",
                "Proteção contra exclusão desligada.",
                "Ative deletion_protection em produção.", "Governança")
        if "tags" not in corpo and comodo in ("Computação", "Dados", "Rede"):
            add("sem-tags", "baixa", f'resource "{tipo}" "{nome}"',
                "Recurso sem tags: custo e dono ficam invisíveis.",
                "Adicione tags de ambiente, dono e centro de custo.", "Governança")
    return rel


def auditar_compose(texto, rel=None):
    rel = rel or Relatorio()
    servicos = re.findall(r"(?m)^  ([\w-]+):\s*$", texto.split("services:")[-1]) \
        if "services:" in texto else []
    rel.recursos += len(servicos)
    linhas = texto.splitlines()
    servico_atual = "compose"
    for n, linha in enumerate(linhas, 1):
        m = re.match(r"^  ([\w-]+):\s*$", linha)
        if m:
            servico_atual = m.group(1)
        def add(regra, sev, comodo, msg, corr):
            rel.achados.append(Achado(regra, sev, comodo, f"servico.{servico_atual}",
                                      n, mascarar(linha.strip()[:110]), msg, corr))
        if re.search(r"privileged:\s*true", linha):
            add("container-privilegiado", "critica", "Computação",
                "Container privilegiado: equivale a root no host.",
                "Remova privileged e conceda só a capability necessária.")
        if "docker.sock" in linha:
            add("socket-docker", "alta", "Computação",
                "Socket do Docker montado: controle total do daemon.",
                "Evite montar o socket; use API com escopo mínimo.")
        img = re.search(r"image:\s*([\w./-]+)(?::([\w.-]+))?", linha)
        if img and (img.group(2) is None or img.group(2) == "latest"):
            add("imagem-latest", "media", "Governança",
                f"Imagem {img.group(1)} sem versão fixa (latest implícito).",
                "Fixe a tag/digest para builds reproduzíveis.")
        porta = re.search(r'["\']?(?:[\d.]+:)?(\d+):\d+["\']?', linha)
        if "ports" not in linha and porta and int(porta.group(1)) in PORTAS_SENSIVEIS \
                and re.search(r"-\s*[\"']?\d+:\d+", linha):
            add("porta-sensivel-publicada", "alta", "Rede",
                f"Porta sensível {porta.group(1)} publicada no host.",
                "Não publique banco/cache; use a rede interna do compose.")
        if re.search(r"(password|senha|secret|token)\s*[:=]\s*[\"']?[^\s\"'${}]+", linha, re.I) \
                and "${" not in linha:
            add("segredo-no-compose", "critica", "Segredos",
                "Segredo literal no docker-compose.",
                "Use arquivo .env fora do Git ou secrets do compose.")
    if servicos and "mem_limit" not in texto and "deploy:" not in texto:
        rel.achados.append(Achado("sem-limite-recursos", "baixa", "Governança",
                                  "docker-compose", 1, "services:",
                                  "Nenhum serviço declara limite de memória/CPU.",
                                  "Defina limites para um serviço não derrubar os outros."))
    return rel


def auditar(texto, nome="infra.tf"):
    """Detecta o formato pelo nome/conteúdo e audita."""
    if nome.endswith((".yml", ".yaml")) or ("services:" in texto and "resource \"" not in texto):
        return auditar_compose(texto)
    return auditar_terraform(texto)


DEMO_TF = '''resource "aws_security_group" "api" {
  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
  tags = { ambiente = "producao" }
}

resource "aws_s3_bucket" "assets" {
  bucket = "assets-prod"
  acl    = "public-read"
}

resource "aws_db_instance" "principal" {
  engine                  = "postgres"
  publicly_accessible     = true
  storage_encrypted       = false
  backup_retention_period = 0
  deletion_protection     = false
  password                = "senha-super-secreta-123"
  tags = { ambiente = "producao" }
}

resource "aws_iam_policy" "ampla" {
  policy = jsonencode({
    Statement = [{ Effect = "Allow", Action = "*", Resource = "*" }]
  })
}

resource "aws_instance" "api" {
  ami                         = "ami-0123456789"
  associate_public_ip_address = true
}
'''

DEMO_COMPOSE = '''services:
  api:
    image: minha-api:latest
    privileged: true
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    environment:
      - DATABASE_PASSWORD=outra-senha-literal
  banco:
    image: postgres:16
    ports:
      - "5432:5432"
'''


def demo_relatorio():
    rel = auditar_terraform(DEMO_TF)
    return auditar_compose(DEMO_COMPOSE, rel)


def imprimir(rel):
    r = rel.resumo()
    sev = r["por_severidade"]
    linhas = [
        f"Pontuação: {r['pontuacao']}/100 · {r['recursos']} recursos · "
        f"{r['total_achados']} achados "
        f"(crítica {sev['critica']}, alta {sev['alta']}, média {sev['media']}, baixa {sev['baixa']})",
        "Por cômodo: " + " · ".join(f"{c} {n}" for c, n in sorted(r["por_comodo"].items())),
    ]
    for a in rel.achados:
        linhas.append(f"[{a.severidade.upper()}] {a.comodo} · {a.recurso} (linha {a.linha}) — {a.mensagem}")
        linhas.append(f"    evidência: {a.evidencia}")
        linhas.append(f"    correção: {a.correcao}")
    return "\n".join(linhas) + "\n"

# ARA 729 · Auditor de Infra

![demo](assets/demo.gif)

<img src="assets/logo.svg" width="96" alt="logo: planta baixa com lupa de inspeção">

**IaC revisada e segura — inspeção cômodo a cômodo da sua casa-infra.**

Ferramenta local e privada (Python 3.12, só stdlib) que audita
Terraform (`.tf`) e `docker-compose.yml` com regras determinísticas,
organiza os achados por cômodo (Rede, Dados, Identidade, Computação,
Segredos, Governança), dá uma pontuação de 0 a 100 e sugere a correção
de cada problema. Segredos encontrados são sempre mascarados.

## O que ele procura

- **Rede**: porta sensível (22, 3389, 5432…) aberta para `0.0.0.0/0`,
  IP público direto, porta de banco publicada no host.
- **Dados**: bucket com ACL pública, banco `publicly_accessible`,
  armazenamento sem criptografia, backup desligado.
- **Identidade**: política IAM com `Action = "*"`.
- **Segredos**: senha/token literal no IaC ou no compose (evidência
  mascarada como `***`).
- **Computação**: container `privileged`, socket do Docker montado.
- **Governança**: imagem `:latest`, recurso sem tags, sem limite de
  memória/CPU, proteção contra exclusão desligada.

Pontuação: 100 − (crítica 25, alta 15, média 8, baixa 3), piso zero.

## Demo (valores reais, determinística e offline)

A demo audita um `main.tf` + `docker-compose.yml` fictícios e bem
malcomportados (os mesmos arquivos de `exemplo/`):

```console
$ ./bin/ara729 demo
ARA 729 Auditor de Infra — demo (main.tf + docker-compose fictícios fixos)
Pontuação: 0/100 · 7 recursos · 17 achados (crítica 5, alta 5, média 4, baixa 3)
Por cômodo: Computação 2 · Dados 4 · Governança 5 · Identidade 1 · Rede 3 · Segredos 2
[CRITICA] Rede · aws_security_group.api (linha 6) — Porta sensível [22] aberta para 0.0.0.0/0 (internet inteira).
    evidência: 0.0.0.0/0
    correção: Restrinja o CIDR à sua rede/VPN ou use bastion/SSM.
[CRITICA] Segredos · aws_db_instance.principal (linha 22) — Segredo escrito literalmente no IaC (vai parar no Git e no state).
    evidência: password = "***"
    correção: Use variável sensível/secret manager, nunca literal.
...
```

![print da planta baixa](assets/print.png)

![gráfico da planta por cômodo](assets/grafico.svg)

## Como rodar

Requer Python 3.12+ (só stdlib, nada para instalar).

```bash
./bin/ara729 demo
./bin/ara729 auditar exemplo/main.tf exemplo/docker-compose.yml
./bin/ara729 grafico assets/grafico.svg
./bin/ara729 serve            # http://127.0.0.1:7290
```

`auditar` sai com código 1 se houver achado crítico ou alto — pronto
para travar um pipeline local.

## Interface web

Uma **planta baixa** desenhada em papel quadriculado: cada cômodo é
colorido pela pior severidade encontrada, com arco de porta e selo de
pontuação. Clique num cômodo para ver os achados, ou cole seu próprio
Terraform/compose e inspecione na hora.

## API JSON (só localhost)

- `GET /api/health` → `{"status":"ok","agente":"ara729","porta":7290}`
- `GET /api/demo` → relatório da demo em JSON
- `POST /api/auditar` com `{"texto":"resource ...","nome":"main.tf"}`

## Testes

```bash
make test    # python3 -m unittest discover -s tests -v
make check   # testes + gráfico byte a byte + demo
```

## Privacidade

Tudo local, só em `127.0.0.1:7290`, sem rede externa. Seu IaC (e os
segredos que ele porventura contenha) nunca sai da máquina — e a
evidência exibida é sempre mascarada.

## Licença

MIT — veja [LICENSE](LICENSE).

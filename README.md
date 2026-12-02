# FilaAED

Fila de dúvidas da turma de Arquitetura de Computadores II.

Grupo 3: Antonio, Isaac, Igor e Leonardo.
PUC Goiás · CMP1059 · N2 2026/2.

O aluno registra a dúvida uma vez. A turma vê a mesma fila. O que já foi respondido continua no histórico. A página roda em um container. O Postgres roda em outro. Os dois sobem juntos com Docker Compose.

## Pré-requisitos

- Docker Desktop instalado e em execução, no modo Linux.
- Navegador.
- Para a medição do SURPREENDA: Python 3 no computador. O script usa só a biblioteca padrão.
- Para a nuvem: conta Google com faturamento ativo (o teste grátis serve) e um repositório Git público.

Nada disso pede compra de máquina. O custo que existe está na seção [Custo](#custo).

## Rodar neste computador

No PowerShell, na pasta deste arquivo:

```powershell
$env:PORTA_HOST = "8088"
docker compose up -d --build
```

No Linux ou no macOS, se a porta 8080 estiver livre, basta:

```bash
docker compose up -d --build
```

A variável `PORTA_HOST` só muda a porta do lado de fora. Dentro do container a aplicação continua na 8080. Nesta máquina a 8080 já estava ocupada, por isso o exemplo local usa 8088.

Abra:

```text
http://127.0.0.1:8088
```

O que tem que aparecer:

- a faixa `Computador local · Docker Desktop · local · banco no host db`;
- três dúvidas já gravadas (Antonio, Isaac e Igor);
- o horário em Brasília.

Saída real de `docker compose ps` nesta máquina, em 30/11/2026:

```text
NAME            IMAGE                SERVICE   STATUS                 PORTS
filaaed-web-1   filaaed-web          web       Up (healthy)           0.0.0.0:8088->8080/tcp
filaaed-db-1    postgres:16-alpine   db        Up (healthy)           5432/tcp
```

A porta 5432 aparece na lista e não está mapeada para o computador. A internet, e mesmo o navegador da máquina, não falam com o Postgres direto. Só o container web fala, pelo nome `db`.

No navegador, a rota de conferência abre uma página com `banco: ok` e `host: db`. Um programa, como o script de medição, recebe o JSON:

```text
http://127.0.0.1:8088/saude
```

```json
{"status":"ok","servico":"web","banco":"ok","banco_host":"db","provedor":"Computador local","maquina":"Docker Desktop","regiao":"local"}
```

Para encerrar:

```powershell
docker compose down
```

`docker compose down -v` também apaga a fila gravada. O próximo `up` recria as três dúvidas iniciais.

### Prints locais

![Fila com as três dúvidas iniciais](docs/prints/01-fila-local.png)

![Dúvida registrada ao vivo](docs/prints/02-duvida-registrada.png)

![Dúvida marcada como respondida](docs/prints/03-respondida.png)

![Rota /saude](docs/prints/04-saude.png)

O print da URL pública fica para depois da publicação: salve em `docs/prints/05-nuvem.png`. A faixa dessa página tem que dizer `Google Cloud`, não `Computador local`.

## Publicar na Google Cloud

A máquina é uma `e2-micro` em `us-central1-a` (Iowa). Essa região entra no free tier. São Paulo não entra: criar a VM em `southamerica-east1` sai do gratuito.

Os dois containers sobem nessa VM, com o mesmo `docker-compose.yml`. O Cloud Run gratuito não guarda o disco do Postgres, por isso a publicação é na VM.

### 1. Repositório

Na pasta do projeto, com o Git instalado e um repositório vazio já criado no GitHub, público:

```powershell
git init
git add .
git commit -m "Publica a FilaAED com Docker Compose."
git branch -M main
git remote add origin https://github.com/USUARIO/filaaed.git
git push -u origin main
```

Troque `USUARIO/filaaed` pelo endereço real. O arquivo `.env` não entra no Git. O arquivo `deploy/env.nuvem` entra, e é ele que a VM usa.

### 2. Projeto na Google

1. Abra https://console.cloud.google.com e entre com a conta Google.
2. Se a conta pedir o teste grátis, pode ativar. Leia a seção [Custo](#custo) antes de criar a VM.
3. Crie um projeto de nome `filaaed`. Anote o **ID** do projeto. Ele não é o nome de exibição.
4. Abra o Cloud Shell, o ícone `>_` no alto da console.

### 3. Criar a VM

No Cloud Shell:

```bash
cd ~
git clone https://github.com/USUARIO/filaaed.git
cd filaaed
bash deploy/criar-vm.sh ID_DO_PROJETO
```

Na primeira vez, o Cloud Shell pede autorização. Aceite. O comando liga a API do Compute Engine, abre a porta 8080 e cria a VM se ela ainda não existe. Pode repetir: ele não cria uma segunda máquina.

No final aparece o IP público. Anote. Ele muda se a VM for desligada.

Se o SSH perguntar `Are you sure you want to continue connecting?`, responda `yes`.

### 4. Subir os dois containers

Ainda no Cloud Shell, na pasta do clone:

```bash
gcloud compute scp --recurse ~/filaaed filaaed:~/ --zone=us-central1-a
gcloud compute ssh filaaed --zone=us-central1-a --command="cd ~/filaaed && bash deploy/subir-na-vm.sh"
```

A primeira vez instala o Docker, cria 1 GB de swap e constrói a imagem. A VM tem 1 GB de RAM; o swap evita que a instalação morra no pico. Espere vários minutos. O fim saudável é `docker compose ps` com os dois serviços `healthy`.

Abra `http://IP:8080`. A faixa tem que mostrar:

```text
Google Cloud · e2-micro · us-central1-a · banco no host db
```

Abra o mesmo endereço no celular, nos dados móveis, sem o Wi-Fi de casa. Esse é o teste do enunciado.

Coloque a URL no slide 3, editando o texto direto no PowerPoint.

### 5. Ligar de novo no dia

O IP muda depois de um desligamento. Na manhã da apresentação, no Cloud Shell:

```bash
cd ~/filaaed
bash deploy/ligar.sh
```

Confira a URL no celular antes de entrar na sala. Atualize o slide se o IP mudou.

### Se a página não abrir

```bash
gcloud compute ssh filaaed --zone=us-central1-a --command="cd ~/filaaed && sudo docker compose ps && sudo docker compose logs web --tail 40"
```

Confira também se o endereço usa a porta 8080 e se a faixa não ficou em `Computador local`. Se ficou, o arquivo `.env` não foi copiado. Rode de novo o `deploy/subir-na-vm.sh` dentro da VM.

## Custo

Preços de tabela conferidos para esta entrega. Não incluem imposto.

| Item | Valor |
| --- | --- |
| e2-micro em us-central1, uma instância, disco standard de 20 GB | US$ 0 no free tier (até as horas do mês e 30 GB-mês de disco) |
| IP público em uso na VM | US$ 0,005 por hora. A cota grátis cobre 1 hora por mês |
| Mês inteiro com a VM ligada, só pelo IP | cerca de US$ 3,65 |
| Um dia de apresentação, cerca de 8 horas | cerca de US$ 0,04 |
| Tráfego de saída | 1 GB por mês grátis a partir da América do Norte |

Não crie a VM em São Paulo. Não crie uma segunda e2-micro. Não aumente o disco além de 30 GB. Não reserve IP estático: parado, ele custa mais (US$ 0,01 por hora) e continua cobrando com a VM desligada.

Se a instância fosse paga o mês inteiro na AWS, Linux, us-east-1, 730 horas, sem disco e sem tráfego, a tabela de novembro de 2026 lista a `t4g.micro` (ARM, Graviton) a US$ 0,0084 por hora, cerca de US$ 6,13, e a `t3.micro` (x86) a US$ 0,0104 por hora, cerca de US$ 7,59.

### Desligar

No Cloud Shell, depois da apresentação:

```bash
cd ~/filaaed
bash deploy/desligar.sh
```

O IP efêmero é solto e deixa de ser cobrado. O processamento da e2-micro já estava no free tier.

## Mapa de arquitetura

O arquivo de uma página é `mapa-arquitetura.pdf` (a origem editável é `mapa-arquitetura.html`).

O navegador chega na porta 8080. O container web fala com o container `db` na rede interna, porta 5432. O volume `pgdata` guarda a fila.

## Dockerfile, linha a linha

O arquivo descreve só o container web.

| Linha | O que faz |
| --- | --- |
| `# ...` | Comentário. O Docker ignora. |
| `FROM python:3.12-slim` | Imagem base: Python 3.12, Debian enxuto. |
| `WORKDIR /app` | Os comandos seguintes acontecem em `/app`, dentro do container. |
| `ENV ...` | Não grava `.pyc`, solta o log na hora, porta 8080, um worker. |
| `COPY requirements.txt .` | Copia só a lista de bibliotecas, para reaproveitar a camada se o código mudar. |
| `RUN pip install --no-cache-dir -r requirements.txt` | Instala Flask, o driver do Postgres e o Gunicorn, sem deixar cache do pip na imagem. |
| `COPY app.py .` | O programa. |
| `COPY templates/ templates/` | O HTML. |
| `COPY static/ static/` | O CSS. |
| `EXPOSE 8080` | Documenta a porta. Não publica sozinho. |
| `CMD ... gunicorn ...` | Sobe um worker do Gunicorn na porta `PORT`. |

A imagem construída aqui ficou com **198 MB**. A do Postgres é a oficial `postgres:16-alpine`, **420 MB**. O teto de memória no Compose é 256 MB para o web e 384 MB para o banco, porque a VM gratuita tem 1 GB.

## SURPREENDA

Medição que o enunciado não pediu. Rode com a aplicação no ar:

```powershell
python scripts/carga.py http://127.0.0.1:8088
```

O script descarta 3 pedidos de aquecimento. Depois mede 20 pedidos um por vez e 20 ao mesmo tempo, todos em `/saude`, que consulta o Postgres.

Medido em 30/11/2026 neste notebook, com os dois containers:

| Modo | Média | Mínimo | Máximo | Tempo total | Erros |
| --- | ---: | ---: | ---: | ---: | ---: |
| Um por vez | 14,2 ms | 10,8 ms | 22,1 ms | 285 ms | 0 |
| 20 ao mesmo tempo | 122,0 ms | 23,6 ms | 218,4 ms | 277 ms | 0 |

Segunda rodada, no mesmo dia: médias de 18,0 ms e 161,6 ms, totais de 360 ms e 336 ms, também com 0 erros.

Memória logo depois da primeira rodada: web 39 MB de 256 MB, banco 25 MB de 384 MB. Em repouso, as duas CPUs ficaram abaixo de 0,1%.

O tempo total não caiu quando os pedidos foram juntos. A média subiu porque havia um worker só. É o argumento da e2-micro: cem alunos mudam o número de workers e as conexões do banco, não o tamanho da CPU.

Não rode esse teste no meio da apresentação. O slide 7 já tem os números. Se rodar de novo na véspera e a média mudar, troque o slide. A conclusão permanece.

## Arquivos

| Arquivo | Função |
| --- | --- |
| `app.py` | A página, a gravação e a rota `/saude`. |
| `templates/index.html` | O HTML da fila. |
| `static/estilo.css` | O visual. |
| `db/init.sql` | Cria a tabela e as três dúvidas, só na primeira vez do volume. |
| `Dockerfile` | A imagem do container web. |
| `docker-compose.yml` | Os dois serviços. |
| `deploy/` | Criar, ligar, subir e desligar a VM. |
| `scripts/carga.py` | A medição do SURPREENDA. |
| `mapa-arquitetura.pdf` | O mapa de uma página. |
| `apresentacao/FilaAED.pptx` | Os slides. |

A senha do banco no Compose é `filaaed`. É senha de demonstração da disciplina. A porta 5432 não é publicada.

## Checklist do enunciado

- Aplicação funcional, com problema definido pelo grupo.
- `Dockerfile` no repositório, e o grupo explica cada linha.
- `docker-compose.yml` com web e Postgres. Grupo de 4: este é o EXTRA-EXTRA. Não vale ponto e não é o SURPREENDA.
- README com pré-requisitos, comandos e prints.
- Mapa de uma página com provedor, máquina, linguagem e o tamanho de cada container.
- SURPREENDA fora do que foi pedido, com a ligação explicada no slide 7.
- Link público: só existe depois da seção [Publicar na Google Cloud](#publicar-na-google-cloud). Sem esse link no dia, a nota de execução na nuvem não fecha.

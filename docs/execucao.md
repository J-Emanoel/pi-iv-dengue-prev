# Guia de execução do DenguePrev

Este guia reúne instalação, preparação das fontes, carga do banco e execução
dos serviços. Execute os comandos PowerShell na **raiz do repositório**.
Os caminhos apresentados nos comandos são relativos a essa raiz.

A apresentação e a arquitetura estão no [README principal](../README.md).
Para entender a função de cada arquivo, consulte o [guia dos fontes](guia-codigo.md).

As etapas de processamento, carga e treinamento são utilizadas conforme o
recurso que precisa ser preparado ou atualizado. Para acessar recursos já
preparados, siga a seção [Executar API e dashboard](#executar-api-e-dashboard).

## Preparar o ambiente

Use Python 3.10 ou superior e execute os comandos PowerShell na raiz do projeto.
Reutilize a `.venv` se ela já existir.

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`requirements.txt` reúne as dependências da aplicação e dos testes, separadas
por comentários. Um único comando prepara o ambiente de desenvolvimento.

Crie `.env` a partir de `.env.example` **se ainda não houver um `.env`**.
Preencha `DATABASE_URL` com a conexão PostgreSQL do projeto. Para usar o banco
compartilhado, obtenha o acesso com o colega que criou o projeto Supabase.
A mesma configuração permite apontar para um PostgreSQL local.

Caracteres especiais da senha precisam ser codificados na URL.
Variáveis do ambiente têm prioridade; o `.env` da raiz precede o antigo
`backend/.env`, que continua aceito por compatibilidade.
O endereço público da API para a interface é configurado em
`frontend/.env`, conforme `frontend/.env.example`. No desenvolvimento local,
o proxy do Vite encaminha `/api` para o backend.

## Compartilhar os arquivos brutos

O ZIP original tem 956.346.013 bytes (aproximadamente 912 MiB) e permanece
preservado localmente. O local definido para distribuição é um anexo da release
[dados-originais-v1](https://github.com/J-Emanoel/pi-iv-dengue-prev/releases/tag/dados-originais-v1)
deste repositório. Para disponibilizar o download, a release precisa estar
publicada com o anexo; apenas concluir o upload no formulário não publica a release.

O GitHub bloqueia arquivos acima de 100 MiB em commits comuns. Em Releases,
cada anexo deve ter menos de 2 GiB; o pacote atual cabe nesse limite.
Veja as [regras de arquivos grandes](https://docs.github.com/en/repositories/working-with-files/managing-large-files/about-large-files-on-github)
e os [limites de Releases](https://docs.github.com/en/repositories/releasing-projects-on-github/about-releases).

Para disponibilizar o pacote:

1. Faça o commit e o push do código e da documentação que descrevem esta base.
2. No GitHub, abra **Releases → Draft a new release**.
3. Crie a tag `dados-originais-v1`, apontando para o commit enviado.
4. Anexe manualmente `arquivos-proj-int-iv.zip` e publique a release.

Cada participante clona o código normalmente, abre essa release e baixa o
anexo `arquivos-proj-int-iv.zip` para a raiz do projeto, sem descompactar.
Os arquivos automáticos **Source code (zip/tar.gz)** contêm o código; o pacote
de dados é o anexo enviado manualmente. O `git clone` não baixa esse anexo.

O ZIP fica fora dos pushes seguintes. Só é necessário baixá-lo novamente
quando houver outra versão dos dados. Preserve a versão anterior e crie outra
release para um novo pacote. Quem apenas consulta a API pode usar os agregados
no banco compartilhado; o ZIP é necessário para reproduzir a inspeção e o ETL.

O [inventário](inventario-bases.json) registra nomes, tamanhos e hashes dos
originais. Após baixar, confira se recebeu exatamente o mesmo pacote:

```powershell
$hashEsperado = (Get-Content -Raw docs/inventario-bases.json | ConvertFrom-Json).input.sha256
(Get-FileHash arquivos-proj-int-iv.zip -Algorithm SHA256).Hash.ToLower() -eq $hashEsperado
```

O resultado deve ser `True`.

## Gerar e conferir os dados

Mantenha `arquivos-proj-int-iv.zip` na raiz, sem descompactar:

```powershell
.venv\Scripts\python.exe -B -m pipelines.etl_sinan
```

O ETL gera `data/processed/dengue_semanal.csv` e
`data/processed/dengue_semanal_resumo.json`. O resumo contém critérios, totais,
exclusões e hashes para conferir a origem. Se esse par já foi gerado pelo ETL
corrigido, não é necessário repetir o processamento.

Para gerar o cadastro nominal do IBGE a partir do mesmo ZIP:

```powershell
.venv\Scripts\python.exe -B -m pipelines.etl_ibge
```

O resultado fica em `data/processed/municipios_ibge.csv`, acompanhado de
`municipios_ibge_resumo.json`, com hashes da origem e da saída. O cadastro
relaciona os códigos de seis e sete dígitos e os nomes oficiais. Esta carga não
preenche população: a série histórica tem seu próprio ETL e tabela anual.

Para obter as publicações oficiais de população e gerar a série:

```powershell
.venv\Scripts\python.exe -B -m pipelines.etl_populacao --baixar
```

O comando reutiliza os arquivos de `data/raw/populacao/` quando seus hashes
conferem; não baixa tudo novamente. Sem `--baixar`, usa somente as cópias locais.
As saídas são `data/processed/populacao_municipal.csv` e seu resumo JSON.

A série mantém o ano de aplicação e a data de referência separados:

- 2020, 2021 e 2024–2026: estimativas oficiais com referência em julho do ano.
- 2022: população censitária da exportação IBGE recebida, referência em agosto de 2022.
- 2023: relação enviada ao TCU baseada no Censo 2022 e malha territorial 2023,
  identificada como `relacao_censitaria`, com referência em agosto de 2022.

Essas referências não formam uma série de estimativas com metodologia uniforme.
2023 não é apresentado como uma estimativa independente. O tipo, a fonte e o
hash acompanham cada registro. A coluna estimada de 2026 do CSV recebido foi
conferida: os 78 valores coincidem com a publicação oficial de 2026, enquanto
a nota do arquivo menciona 2024. O ETL usa a fonte anual oficial para essa série.

Para gerar o clima e os vínculos geográficos, depois do cadastro IBGE:

```powershell
.venv\Scripts\python.exe -B -m pipelines.etl_inmet
.venv\Scripts\python.exe -B -m pipelines.vincular_estacoes --baixar
```

O primeiro comando lê 74 CSVs das estações ES diretamente dos seis ZIPs INMET,
sem extrair o pacote inteiro. Gera `estacoes_inmet.csv`, `clima_semanal_inmet.csv`
e `clima_inmet_resumo.json` em `data/processed/`. O resumo registra metadados
anuais, hashes e contagens de medições ausentes e inválidas.

Os horários originais permanecem em UTC; a semana de domingo a sábado é
calculada em `America/Sao_Paulo`, para acompanhar as datas locais do SINAN.
Chuva é a soma das horas válidas; temperatura e umidade são médias das medições
válidas. Há contagens por sensor e cobertura em relação às 168 horas da semana,
inclusive nas semanas parciais das bordas do período. Ausência permanece nula;
chuva zero continua zero. Não há preenchimento automático de lacunas.
[Orientações do INMET sobre os dados](https://portal.inmet.gov.br/noticias/saiba-como-acessar-os-dados-meteorol%C3%B3gicos-dispon%C3%ADveis-no-site-do-inmet).

O segundo comando obtém os centroides oficiais dos 78 municípios pela API de
malhas do IBGE e guarda o snapshot em `data/raw/geografia/`. A versão dos pontos
é conferida por hash; execuções seguintes reutilizam o arquivo. Sem `--baixar`,
usa somente a cópia local. Gera `vinculos_municipios_estacoes.csv` e seu resumo.
Para cada município/ano, escolhe a menor distância ao centroide entre as estações
ES presentes naquele pacote anual, usando as coordenadas da estação naquele ano.
O cadastro de estações, por sua vez, mostra o último metadado disponível.
[API de malhas do IBGE](https://servicodados.ibge.gov.br/api/docs/malhas?versao=3).

São 468 associações em 2020–2025, com distância máxima de 74,030 km. Não são
escolhidas estações ausentes do pacote anual nem são considerados altitude e
relevo. A adequação meteorológica e os limites mínimos de cobertura serão
avaliados antes do ML. Entre as 3.873 semanas de estação, 316 não têm chuva
válida, 161 não têm temperatura válida e 349 não têm umidade válida.

Valide a fonte antes da carga. Este comando **não conecta nem altera o banco**:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco
```

Para conferir somente o cadastro nominal, use o mesmo comando com `--municipios`.
Para conferir a população anual, use `--populacao`; para o clima, `--clima`;
para as associações geográficas, `--vinculos`. Todos os modos de conferência
funcionam sem conexão ao banco até receberem `--aplicar`.

## Aplicar no banco

Com a conexão configurada e o banco de destino conferido:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --aplicar
```

O script cria tabelas ausentes e sincroniza os anos cobertos pela fonte em uma
transação: corrige quantidades, remove cópias e linhas fora do agregado e insere
chaves faltantes. Não soma as cópias. Preserva os demais anos, o primeiro ID de
cada chave mantida e os nomes/populações já cadastrados. Em banco novo, os nomes
municipais ficam como códigos até a integração do IBGE.

Antes de corrigir ou excluir linhas existentes, grava os agregados em
`data/interim/backups/`. Falha no backup interrompe a operação; falha no banco
reverte a transação. Duplicados em anos fora da fonte interrompem a carga para
revisão. Um índice único impede novas cópias por município, ano e semana.
Repetir a mesma carga mantém os IDs e deve resultar em zero alterações de dados.

Para aplicar os nomes do IBGE, depois de gerar e conferir o cadastro:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --municipios --aplicar
```

Essa operação atualiza somente os nomes, preserva códigos/populações e todos
os casos de dengue, e salva um backup dos municípios antes de modificá-los.

Para carregar a série populacional:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --populacao --aplicar
```

O carregador cria `populacoes_municipais` quando necessário e sincroniza por
município/ano, preservando casos e cadastro. Na primeira carga insere 546 linhas;
repetir a mesma fonte mantém os dados. Revisões de linhas existentes recebem
backup antes da atualização. A definição das tabelas fica em `backend/models.py`;
o SQLAlchemy gera o DDL necessário ao criar tabelas ausentes. Alterações futuras
em tabelas existentes precisarão de migrações próprias; não mantemos uma cópia
manual do DDL que apenas repita os modelos.

O antigo campo `municipios.populacao` é mantido por compatibilidade e não deve
ser usado como denominador de todos os anos. Consulte a tabela anual e sua
`data_referencia`, `tipo` e `observacao`. A definição dos indicadores e a
avaliação de cobertura do SINAN continuam pendentes.

Para carregar as estações e o clima, seguidos dos vínculos municipais:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --clima --aplicar
.venv\Scripts\python.exe -B -m backend.povoar_banco --vinculos --aplicar
```

São criadas as tabelas `estacoes_inmet`, `clima_semanal` e `municipios_estacoes`,
conforme os modelos Python. Os vínculos exigem municípios e estações previamente
cadastrados. Cada comando usa transação, validação de chaves e backup antes de
revisar dados existentes. Repetir a mesma fonte mantém as linhas; divergências
fora da fonte no período coberto interrompem a carga para revisão. Casos,
nomes e populações existentes são preservados. Esta carga já foi aplicada e
conferida no Supabase compartilhado; não é necessário repeti-la para usar a API.

Para preparar a base analítica após carregar as fontes:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --analitica
.venv\Scripts\python.exe -B -m backend.povoar_banco --analitica --aplicar
```

O primeiro comando confere o calendário sem conectar. O segundo acrescenta
366 linhas em `calendario_epidemiologico` e cria a visão `base_analitica_semanal`
em uma transação. A tabela de calendário é definida em `backend/models.py`;
a consulta da visão fica em `backend/analitica.py`, e seu SQL é gerado pelo
SQLAlchemy. Não há outro arquivo manual reproduzindo essas definições.

A visão consulta as tabelas de origem a cada acesso, sem manter uma cópia física
dos resultados. Revisões nas fontes aparecem nela automaticamente. Repetir a
preparação não duplica o calendário nem modifica as fontes. Datas de calendário
divergentes ou perda/multiplicação das contagens interrompem a preparação.
No PostgreSQL 15 ou superior, usa `security_invoker` para respeitar as permissões
de quem consulta as tabelas. [Documentação de visões PostgreSQL](https://www.postgresql.org/docs/current/sql-createview.html).

A integração usa município, ano e semana epidemiológica; população e vínculo
são associados pelo respectivo ano. Cada linha mantém as referências
populacionais, estação, método/distância do vínculo e cobertura dos sensores.
`registros_notificados = null` indica ausência na extração; zero exige uma
linha com zero explicitamente gravada na origem. Sem registros ou denominador,
`registros_por_100_mil` permanece nulo. O campo legado `municipios.populacao`
não participa desse cálculo.

`cobertura_epidemiologica_validada` e `representatividade_climatica_validada`
permanecem falsos. 2026 é identificado como fonte SINAN parcial; seu calendário
completo permite visualizar lacunas, inclusive após os últimos registros do
pacote, sem apresentar essas semanas como observações completas.

Para uma consulta no SQL Editor do Supabase:

```sql
SELECT nome_municipio, ano, semana_epidemiologica,
       registros_notificados, registros_por_100_mil,
       precipitacao_mm, cobertura_precipitacao_pct
FROM public.base_analitica_semanal
WHERE codigo_ibge = '320530' AND ano = 2025
ORDER BY semana_epidemiologica;
```

Para conferir e carregar a série estadual, após executar a comparação de fontes:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --sesa
.venv\Scripts\python.exe -B -m backend.povoar_banco --sesa --aplicar
.venv\Scripts\python.exe -B -m backend.povoar_banco --analitica-sesa --aplicar
```

O modo `--sesa` valida CSV, resumo, totais anuais, cadastro e versões dos três
arquivos públicos. Com `--aplicar`, sincroniza somente `notificacoes_sesa` em
transação, com backup antes de revisões. Cada agregado registra a referência
`DATA_NOTIFICACAO`, a URL oficial e os hashes do conjunto de fontes e do CSV.
Chaves antigas fora da fonte no período coberto interrompem a carga para revisão.

O modo `--analitica-sesa` prepara a visão estadual com 261 semanas em 2020–2024,
usando as mesmas regras de população e vínculo/clima anuais. Sem `--aplicar`,
somente confere o calendário. A estrutura física está em `backend/models.py`;
as duas visões são geradas em `backend/analitica.py`, com fonte explícita.
SINAN e SESA nunca são somados ou usados para preencher lacunas um do outro.

Essa carga e a visão estadual já foram aplicadas e conferidas no Supabase.
Para consultar a série adotada para o ML, use `public.base_analitica_sesa`,
por exemplo com o mesmo filtro municipal/ano do SQL anterior.

## Executar API e dashboard

API, em um terminal na raiz:

```powershell
.venv\Scripts\python.exe -m uvicorn backend.main:app --reload
```

Consulte `http://127.0.0.1:8000/docs` para testar as rotas:

- `GET /health`: verifica a API, sem testar a conexão com o banco.
- `GET /municipios`: lista municípios cadastrados.
- `GET /casos`: consulta o histórico, com filtros opcionais `ano`,
  `codigo_municipio` e `semana`; inclui `nome_municipio` na resposta.
- `GET /populacoes`: referências populacionais e suas fontes, com filtros
  opcionais `ano` e `codigo_municipio`.
- `GET /estacoes`: catálogo INMET com coordenadas e último metadado disponível.
- `GET /clima`: observações semanais por estação e cobertura por sensor, com
  filtros opcionais `ano`, `codigo_estacao` e `semana`.
- `GET /vinculos-estacoes`: associação geográfica, distância, referências e
  limitações, com filtros opcionais `ano` e `codigo_municipio`.
- `GET /base-analitica`: calendário e fontes integradas, com filtros `ano`,
  `codigo_municipio` e `semana`. Retorna até 500 linhas por padrão; use `limite`
  (máximo 5.000) e `deslocamento` para paginar, na ordem de data e código municipal.
- `GET /cobertura`: diagnóstico por município/ano, com filtros `ano` e
  `codigo_municipio`. Informa semanas com/sem registros, presença de população,
  vínculo, clima e cobertura horária dos três sensores.
- `GET /base-sesa`: série estadual de 2020–2024 por notificação com população,
  clima e versões, usando os mesmos filtros e paginação de `/base-analitica`.
- `GET /cobertura-sesa`: diagnóstico da série estadual, com filtros `ano`,
  `codigo_municipio` e `cobertura_minima_clima_pct`.
- `GET /modelo`: estratégia selecionada, versão do experimento, fonte, período,
  métricas de validação/teste e limitações.
- `GET /previsoes`: estimativas de uma semana para os municípios, com filtros
  opcionais `data_inicio` (domingo do alvo) e `codigo_municipio`.
- `GET /assistente/status`: configuração local do Groq, sem exibir a chave nem testar acesso ao provedor.
- `POST /assistente`: pergunta em linguagem natural, fonte e histórico opcional; retorna explicação e consultas executadas.
- `GET /documentos`: fontes e versão da base documental local.
- `GET /documentos/busca?pergunta=...`: recupera até três trechos, sem chamar o Groq.

Exemplo: `/vinculos-estacoes?ano=2025&codigo_municipio=320530` retorna o vínculo
de Vitória à estação A612, a aproximadamente 1,248 km do centroide municipal.
`/clima?ano=2025&codigo_estacao=A612` consulta suas observações e coberturas.
Essas medidas são da estação, sem atribuição de medição municipal direta.

Exemplos integrados:

- `/base-analitica?ano=2025&codigo_municipio=320530`: 53 semanas de Vitória.
- `/cobertura?ano=2025&codigo_municipio=320530&cobertura_minima_clima_pct=80`:
  diagnóstico com pelo menos 80% das 168 horas válidas em cada sensor.
- `/base-sesa?ano=2024&codigo_municipio=320530`: as 52 semanas de Vitória
  na série estadual, com `fonte_serie=sesa_esus_vs` e referência explícita.

O limiar de clima é ajustável de 0 a 100 e tem padrão exploratório de 80%, sem
valor normativo ou seleção automática para ML. Mesmo com limiar zero, é exigida
ao menos uma medição válida por sensor. `presenca_semanas_sinan_pct` mede somente
semanas com alguma linha na extração, não a proporção dos casos reais capturados.
`semanas_com_fontes_e_cobertura` conta coincidências técnicas de registros,
população e sensores acima do limiar; não valida completude ou aptidão preditiva.

### Interface React/Vite

O frontend fica em `frontend/` e utiliza React, TypeScript e Vite. O ambiente
foi validado com Node.js 24.16.0 e npm 11.13.0; as versões compatíveis estão em
`engines` de `frontend/package.json`. O backend continua em Python.

Com a API em execução, abra outro terminal na raiz:

```powershell
npm.cmd --prefix frontend ci
npm.cmd --prefix frontend run dev
```

Execute cada linha separadamente, mantendo esse terminal aberto na raiz do
projeto. `--prefix frontend` seleciona a pasta do frontend, sem precisar de
`cd`. Para uma instalação já preparada, basta executar a segunda linha.

No PowerShell, `npm.cmd` funciona mesmo quando a política local bloqueia
`npm.ps1`; não é necessário alterar a política de execução. A `.venv` é o
ambiente Python do backend e não é necessária para iniciar o frontend.

Abra `http://127.0.0.1:5173`. As páginas são:

- **Histórico** (`/`): escolha município e ano; os registros, o gráfico e a
  tabela se atualizam automaticamente. “Experimentar com Vitória” seleciona
  essa cidade nos dados reais. “Ver todos os municípios” retorna à consulta
  estadual e ao ranking. “Baixar dados (CSV)” exporta a seleção atual.
- **Mapa municipal**, dentro do Histórico: selecione uma cidade pelo desenho
  ou pelo teclado. Alterne entre registros e registros por 100 mil habitantes.
  Os totais do mapa são do intervalo escolhido; o hachurado indica valor ausente.
- **População e clima**, dentro do Histórico: consulte o denominador anual e
  a taxa descritiva. Com uma cidade selecionada, alterne chuva, temperatura e
  umidade e ajuste a cobertura mínima por sensor. A média é das médias semanais
  aceitas; a chuva soma somente as semanas aceitas. O critério é exploratório.
- **Comparar** (`/comparacao`): selecione duas cidades, fonte, ano e intervalo
  de semanas. A API soma somente as semanas observadas em comum. A tela mostra
  totais, diferença em relação à primeira cidade, gráfico, tabela e exportação
  CSV. “Inverter cidades” altera a referência da diferença.
- **Previsões** (`/estimativas`): selecione um município para destacar seu
  resultado, período, última contagem e motivo quando faltarem dados. O ano
  epidemiológico vem da API. A explicação do método e da avaliação fica abaixo.
- **Assistente** (`/assistente`): selecione uma cidade, se necessário, escreva
  no campo “Sua pergunta” e clique em “Enviar pergunta”. Os exemplos apenas
  preenchem o texto. Leia a resposta, consulte suas referências e use “Fazer
  outra pergunta” para voltar ao campo ou “Nova conversa” para limpar o histórico.

Cada página possui a seção expansível “Como usar esta página” ao final do
conteúdo. O acesso “Como usar” no topo abre essa seção e leva até ela. A base
consultada está identificada nos filtros; abra “Alterar base” para escolher
SINAN ou SESA/e-SUS VS. O assistente não exige selecionar um ano: perguntas
sobre um período específico devem incluí-lo no texto.

Os filtros de fonte, ano, município e semanas ficam no endereço; na comparação,
o segundo município também fica no link. “Copiar consulta” permite compartilhar
essa seleção. Voltar/avançar no navegador restaura os filtros. O atalho
“8 semanas até o último registro” seleciona um intervalo contínuo que termina
na última observação da cidade (ou da fonte na consulta estadual); não oculta
lacunas internas. “Ano inteiro” restaura todas as semanas do calendário.

O histórico lê uma grade anual por fonte e ano; as trocas de município e de
semanas usam essa grade localmente. `GET /comparacao` reutiliza a operação do
assistente, retorna as séries e os totais nas semanas comuns e não chama o Groq.
Exemplo na documentação `/docs`: fonte `sinan`, ano `2026`, semanas `40` a `43`,
códigos `320530` e `320520`. Não é necessário fornecer uma chave Groq para essa rota.

O mapa utiliza `frontend/src/features/panorama/municipios-es.json`, recurso
pequeno versionado, obtido da API pública de malhas do IBGE em 22/11/2026.
O próprio arquivo contém URL, data e SHA-256 dos bytes originais, anteriores à
formatação e à inclusão desses metadados. O original fica em
`data/raw/geografia/malha_municipios_es.geojson`, ignorado pelo Git. O frontend
desenha a malha localmente e não depende de mapas externos durante o uso.
É uma malha simplificada fixa para visualização, sem uso cadastral ou garantia
de reconstrução dos limites territoriais de cada ano histórico.

Os dados são lidos da API; não há modo demonstrativo nem preenchimento de
ausências com zero. Mudar a fonte seleciona seu último ano configurado.
No assistente, trocar fonte ou município inicia uma nova conversa. O município
selecionado acompanha cada pergunta enviada; sem seleção, vale o texto escrito.
O envio é explícito, fica bloqueado enquanto aguarda a resposta e não tem
retry automático no frontend. Em caso de falha, o texto é preservado para uma
tentativa manual. Selecionar um exemplo, limpar a conversa ou mudar filtros
não chama o Groq.

Por padrão, o Vite encaminha `/api` para `http://127.0.0.1:8000`. Para mudar o
destino local, crie `frontend/.env.local` a partir de
`frontend/.env.example`, ajuste `API_PROXY_TARGET` e reinicie o Vite.
`VITE_API_BASE_URL` é público e configura o prefixo usado pelo navegador.
O `.env` confidencial da raiz pertence ao backend; chaves Groq e credenciais
de banco não devem ser copiadas para variáveis `VITE_*`.

`package-lock.json` é versionado para reproduzir a instalação com `npm.cmd --prefix frontend ci`.
`node_modules/`, `dist/`, `.npm-cache/` e configurações locais ficam ignorados
pelo Git. Na raiz do projeto, os comandos de verificação são:

```powershell
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
npm.cmd --prefix frontend run format
```

`build` verifica os tipos e gera `frontend/dist/`. As páginas são carregadas
separadamente para reduzir o código inicial. `format` padroniza o código com
Prettier. Os testes usam respostas simuladas, sem consumir a cota Groq.

O proxy configurado é de desenvolvimento. Na Vercel, `frontend/vercel.json`
serve as rotas React com fallback para `index.html`; configure
`VITE_API_BASE_URL=https://dengueprev-api.onrender.com` no build publicado.
As origens permitidas da API são explícitas em `CORS_ORIGINS`. O servidor de
desenvolvimento escuta em loopback.

As consultas GET possuem prazo de 90 segundos para acomodar o primeiro acesso
ao serviço; o chat mantém prazo de 120 segundos. Após oito segundos, a interface
explica que o serviço pode estar iniciando. Não há reenvio automático. Um HTTP
429 com `Retry-After` bloqueia temporariamente o botão de envio, preservando a
pergunta para nova tentativa manual.

### Uso público e cota do assistente

O chat é público e pode ser usado diretamente pelo formulário. As tentativas
admitidas compartilham uma cota persistente no backend. A chave `GROQ_API_KEY`
fica somente no servidor; não crie variáveis `VITE_*` para credenciais.

O código já possui os seguintes padrões, ajustáveis no backend/Render:

| Variável | Padrão |
| --- | --- |
| `ASSISTENTE_LIMITE_MINUTO` | `3` perguntas por janela de minuto UTC, para todo o projeto. |
| `ASSISTENTE_LIMITE_DIA` | `20` perguntas por dia UTC, para todo o projeto. |
| `CORS_ORIGINS` | Vercel e os endereços locais definidos em `.env.example`. |

CORS regula origens dos navegadores. Chamadas diretas à API também utilizam
a mesma cota, inclusive sem cabeçalho `Origin`. Sem armazenamento da cota
disponível, o chat recusa o envio.

Prepare o armazenamento usando a mesma conexão/usuário do backend:

```powershell
.venv\Scripts\python.exe -B -m backend.controle_uso --preparar
```

O comando cria apenas `controle_uso_assistente` e sua linha de controle, sem
zerar uma cota existente. Habilita RLS no PostgreSQL; o usuário proprietário
que prepara a tabela atende o backend. No Supabase configurado nesta máquina,
o preparo já foi executado. Se o Render utilizar outro banco, execute o preparo
nesse destino antes de ativar esta versão do chat.

Há uma pergunta em processamento por vez para todo o projeto. Tentativas
admitidas contam mesmo quando a LLM falha, porque o provedor pode ter consumido
tokens. Corpo inválido e limites recusados não consomem essa cota. Uma reserva
abandonada após falha do processo expira em dez minutos. Desenvolvimento e
produção compartilham a cota quando usam o mesmo banco.

Os limites medem perguntas admitidas, não o saldo exato de tokens da conta
Groq; continue acompanhando o painel de uso do provedor. Depois de publicar,
confira o formulário público, os bloqueios de uso e as consultas de dados.
A avaliação de uma resposta real da IA é uma etapa separada, com consumo controlado.

## Comparar fontes antes do ML

Além do recurso mensal do catálogo estadual, a [página oficial de microdados
SESA](https://app.wiki.saude.es.gov.br/pt-br/vigilanciasaude/sistema-de-informacao-e-dados/microdados)
oferece arquivos individuais de dengue. Foram analisados os pacotes de
2020–2022, 2023 e 2024. As entradas de 2025 e 2026 não têm link nessa página
na versão consultada em 17/11/2026.

```powershell
.venv\Scripts\python.exe -B -m pipelines.avaliar_fontes --baixar
```

O comando reutiliza arquivos locais quando seus hashes conferem. Sem
`--baixar`, usa apenas os arquivos já presentes em `data/raw/sesa/`.
Requer também o cadastro, clima e vínculos gerados nas etapas anteriores.
As versões dos três arquivos estaduais estão fixadas por tamanho e SHA-256
no código. Uma alteração da publicação exige revisão da referência.

O processamento lê os sete pacotes SINAN recebidos e os três arquivos SESA,
compara residentes do ES com códigos conhecidos e usa **data de notificação
nas duas fontes**. A série atual do banco, por primeiros sintomas, permanece
como estava. Não somamos fontes nem estimamos uma taxa de cobertura a partir
de suas diferenças; universos, revisões e datas de extração também diferem.

Saídas locais, fora do Git:

- `data/processed/avaliacao_fontes_resumo.json`: versões, critérios, exclusões,
  presença semanal e diagnóstico de continuidade para o ML.
- `data/processed/comparacao_fontes_mensal.csv`: totais por mês de notificação.
- `data/processed/sesa_notificacoes_semanais_candidata.csv`: 13.290 agregados
  por município e semana de notificação, somando 521.193 registros em 2020–2024.

O resumo distingue ano-calendário dos meses e ano epidemiológico das semanas.
O agregado estadual não é aceito pelo carregador SINAN; tem modo próprio `--sesa`. O script de comparação não
conecta ao banco, não modifica fontes e não exporta identificadores individuais.
Mantém semanas ausentes e informa códigos inválidos e identificadores repetidos,
sem deduplicação automática.

A definição adotada para a série estadual é prever registros notificados uma semana à
frente, usando quatro semanas anteriores: treino em 2020–2022, validação em
2023 e teste em 2024. O diagnóstico exige continuidade sem inventar zeros e,
para os exemplos com clima, pelo menos 80% de horas válidas em cada variável
das quatro semanas anteriores. O clima da semana futura não seleciona esses
exemplos. O limiar é exploratório, e a seleção de semanas observadas precisa
ser documentada ao interpretar as métricas. A comparação de fontes não treina
modelos; o treinamento tem comandos próprios, descritos a seguir.

## Preparar e avaliar o ML

Os comandos sem `--fonte` mantêm o experimento SESA de 2020–2024.

```powershell
.venv\Scripts\python.exe -B -m ml.preparar_dados
.venv\Scripts\python.exe -B -m ml.treinar
```

O primeiro comando consulta a visão estadual em transação somente de leitura.
Gera `data/processed/ml/<dataset_id>/base_sesa.csv`, `exemplos.csv` e `resumo.json`.
O identificador inclui os hashes do snapshot, dos exemplos e do protocolo.
`data/processed/ml/atual.json` aponta para o dataset preparado mais recentemente.
Para repetir sem conexão, use `ml.preparar_dados --input CAMINHO/base_sesa.csv`.

O segundo comando confere os hashes, ajusta os candidatos em 2020–2022,
seleciona por MAE/RMSE de 2023 e reajusta o escolhido em 2020–2023 para o teste
final de 2024. Cada exemplo usa quatro semanas anteriores ao alvo, com lags
por município e calendário consecutivo. O clima da semana futura não entra.
População é metadado para normalização retrospectiva, fora das entradas do modelo.

Cada execução grava `modelo.joblib`, `avaliacao.json`, `previsoes_validacao.csv`
e `previsoes_teste.csv` em uma pasta própria sob `ml/models/`. O ponteiro
`ml/models/atual.json` identifica a execução mais recente. Dados e artefatos
permanecem fora do Git; o código, os testes e o relatório de avaliação são versionados.
Somente artefatos locais de origem conhecida devem ser carregados.

As bibliotecas usadas são Pandas, NumPy, Scikit-learn e Joblib, declaradas no
único `requirements.txt`. Nesta rodada, a estratégia selecionada foi a
persistência; ela repete a última contagem e não demonstrou antecipação de
mudanças. Os resultados dos modelos de árvores permanecem registrados na
avaliação. Consulte o [relatório completo](avaliacao-ml.md) antes de interpretar
as métricas como desempenho em todos os municípios ou períodos.

## Transportar os modelos para outro ambiente

As previsões dependem de arquivos que não entram no Git. O pacote de modelos
reúne somente as duas execuções ativas, avaliações e snapshots agregados ligados
a elas. Ele não contém `.env`, credenciais, ZIPs brutos, experimentos antigos ou
os PDFs completos. O código e a base documental continuam vindo do repositório.

Para gerar um pacote novo, use um nome de arquivo ainda não existente:

```powershell
.venv\Scripts\python.exe -B -m scripts.pacote_modelos exportar data/interim/modelos-dengueprev.zip
.venv\Scripts\python.exe -B -m scripts.pacote_modelos conferir data/interim/modelos-dengueprev.zip
```

O comando informa o SHA-256 do ZIP e as versões de Python, NumPy, scikit-learn,
Pandas e Joblib registradas nos experimentos. Compartilhe o pacote e seu hash
com o responsável pelo ambiente, usando um anexo de Release como os dados
originais. Não adicione esse ZIP ao commit.

No outro ambiente, obtenha um pacote de origem conhecida e confira o hash
informado pelo responsável. Na raiz do clone, substitua os campos do exemplo:

```powershell
python -B -m scripts.pacote_modelos restaurar CAMINHO/modelos-dengueprev.zip --sha256 HASH_DO_ZIP --destino .
```

`restaurar` confere todos os caminhos e hashes antes de copiar. Arquivos idênticos
são reutilizados; qualquer arquivo diferente no destino interrompe a operação
antes da cópia. O comando não substitui outra execução configurada silenciosamente.
Ele não instala bibliotecas, não carrega o Joblib e não modifica o banco.

Mantenha apenas o `requirements.txt` principal. Para usar o pacote atual,
instale versões compatíveis com o ambiente registrado: Python 3.13,
scikit-learn 1.9.1, NumPy 2.5.5, Pandas 2.3.3 e Joblib 1.6.0. Por exemplo,
em um ambiente novo destinado a esse pacote:

```powershell
python -m pip install -r requirements.txt "scikit-learn==1.9.1" "numpy==2.5.5" "pandas==2.3.3" "joblib==1.6.0"
python -m pip check
```

O carregador da aplicação também verifica a compatibilidade entre modelo,
snapshot e dependências antes de prever. Se outro pacote indicar versões
diferentes, use as versões dele ou reproduza o treinamento.

No Render, restaurar manualmente os arquivos uma única vez pode não bastar:
o responsável precisa integrar a obtenção/restauração do pacote à preparação
de cada deploy ou usar o armazenamento persistente já configurado no serviço.
Confirme a estratégia adotada antes de alterar o processo existente. Consulte
as [regras de persistência do Render](https://render.com/docs/disks).

## Conferir a entrega e a publicação

Com a API local iniciada, execute:

```powershell
.venv\Scripts\python.exe -B -m scripts.verificar_entrega --api http://127.0.0.1:8000
```

Para conferir o backend publicado:

```powershell
.venv\Scripts\python.exe -B -m scripts.verificar_entrega --api https://dengueprev-api.onrender.com
```

O roteiro faz somente GET e um preflight OPTIONS. Confere oito grupos:
versão/processo, 78 municípios, histórico/modelo/previsão de cada fonte,
comparação de Vitória/Vila Velha, catálogo/busca documental, configuração
Groq e CORS. Totais comparativos são recalculados a partir das séries recebidas.
Não envia perguntas ao Groq, não consome a cota do chat e não modifica o banco.
Saída 0 significa aprovação dessas verificações; saída 1 indica pendências.
Um `/health` positivo sozinho não comprova disponibilidade dos outros recursos.

### Testes automáticos no GitHub

`.github/workflows/verificacoes.yml` executa as suítes Python e frontend e a
compilação em pushes e pull requests. Também pode ser iniciado em Actions pelo
evento manual. O workflow usa apenas permissão de leitura do repositório,
SQLite e provedores simulados: não precisa de secrets Supabase/Groq e não
publica a aplicação. Sua primeira execução remota depende do próximo push.
As ações usadas seguem a documentação oficial de
[Python](https://github.com/actions/setup-python) e
[Node.js](https://github.com/actions/setup-node).

### Alinhamento com o responsável pelo Render

Na conferência de 27/11/2026, a versão local 0.13.0 passou nos oito grupos com
o Supabase real. A API publicada ainda era anterior a essa versão; seus dados,
modelos e documentos responderam, mas o CORS retornou `*`. O ambiente publicado
indicou GPT-OSS 20B, enquanto o `.env` local continuou com GPT-OSS 120B. Os testes
reais de 27/11 usaram 20B por configuração temporária do processo, sem alterar
o `.env`, conforme [avaliação do assistente](avaliacao-assistente.md).

Antes da demonstração, o responsável pelo serviço deve:

1. Conferir em Deploys qual commit está ativo e se o branch vinculado é `main`.
2. Garantir a restauração dos modelos e suas versões de dependências em cada
   publicação, usando o pacote ou a estratégia existente no serviço.
3. Manter `DATABASE_URL` e `GROQ_API_KEY` somente no backend. Registrar o
   `GROQ_MODEL` efetivo e usar esse modelo na avaliação da demonstração.
4. Configurar `CORS_ORIGINS` com a origem Vercel e, se necessário, as origens
   locais do `.env.example`; retirar eventual `*`. A cota possui padrões no
   código e sua tabela já foi preparada no Supabase compartilhado.
5. Publicar o último commit. Se o deploy automático estiver desativado, usar
   **Manual Deploy → Deploy latest commit**. Conferir os logs antes de repetir.
6. Aguardar o deploy da interface e repetir `scripts.verificar_entrega` na API
   publicada. Depois testar uma pergunta real pelo formulário e conferir as
   referências e o consumo retornados.

A automação de testes e a publicação são processos diferentes. O comportamento
do deploy automático depende da configuração do serviço; veja a
[documentação de deploy do Render](https://render.com/docs/deploys).

### Roteiro de demonstração

1. No Histórico, escolher SINAN, Vitória, 2026 e semanas 40–43; explorar o
   gráfico, o mapa e a exportação do recorte.
2. Em Comparar, escolher Vitória e Vila Velha no mesmo intervalo. Na extração
   conferida, são quatro semanas comuns, 123 e 210 registros, diferença de 87.
3. Em População e clima, selecionar uma cidade e alternar sensor/cobertura.
   Explicar as lacunas e a referência populacional anual.
4. Em Previsões, conferir as datas do snapshot e do alvo. A persistência SINAN
   disponível estima 01–07/11/2026; não apresenta a semana atual automaticamente.
5. No Assistente, enviar uma pergunta documental e abrir suas referências.
   Uma sugestão não envia a pergunta automaticamente. Respeitar a cota global;
   não consumir vinte perguntas só para demonstrar o bloqueio diário.
6. Explicar as limitações de cobertura, clima por proximidade, previsões
   retrospectivas e fidelidade da IA. A avaliação não garante respostas futuras.

A conferência visual em desktop/celular e com usuários continua necessária.
O navegador controlado estava indisponível nesta sessão; os testes de frontend
usam DOM simulado e não substituem essa revisão.

## Atualização SINAN e INMET de 2026

A carga já foi aplicada no Supabase compartilhado. Para consultar e treinar
usando esse banco, não é necessário reaplicar os dados. Cada integrante gera
seus artefatos locais com:

```powershell
.venv\Scripts\python.exe -B -m ml.preparar_dados --fonte sinan
.venv\Scripts\python.exe -B -m ml.treinar --fonte sinan
```

SINAN mantém `DT_SIN_PRI`, conferido com `SEM_PRI`, e município de residência.
O protocolo seleciona em 2024 e avalia em 2025. Alvos de 2026 não entram no
treinamento nem na seleção. O snapshot termina na última semana SINAN observada,
mantendo as lacunas municipais. Dados ficam em `data/processed/ml/sinan/` e
modelos/avaliações em `ml/models/sinan/`, com ponteiros próprios. Para reprodução
offline, use `--input CAMINHO/base_sinan.csv --fonte sinan` na preparação.

Para reproduzir as fontes ou configurar outro banco, baixe os ZIPs das URLs de
[fontes-2026.json](fontes-2026.json). Guarde-os sem extrair em
`data/raw/sinan/DENGBR26.csv.zip` e `data/raw/inmet/2026.zip`. Tamanho e SHA-256
precisam corresponder às versões conferidas. Uma publicação revisada exige
revisar esse inventário. O ZIP original continua intacto.

```powershell
.venv\Scripts\python.exe -B -m pipelines.etl_sinan
.venv\Scripts\python.exe -B -m pipelines.etl_sinan --input data/raw/sinan/DENGBR26.csv.zip --years 2026 --conferir-2026 --output-csv data/processed/atualizacao_2026/dengue_semanal.csv --output-json data/processed/atualizacao_2026/dengue_semanal_resumo.json
.venv\Scripts\python.exe -B -m pipelines.etl_inmet --atualizacao-2026 data/raw/inmet/2026.zip
.venv\Scripts\python.exe -B -m pipelines.vincular_estacoes
.venv\Scripts\python.exe -B -m backend.povoar_banco --atualizacao-2026
```

O primeiro comando gera somente SINAN 2020–2025 do pacote original, evitando
reaplicar a versão antiga de 2026. O segundo gera um CSV anual separado com a
versão nova. O INMET combina as horas antes de agregar: a semana 53 de 2025
atravessa os dois pacotes e é recalculada sem somar médias nem duplicar linhas.
A associação geográfica usa a mesma regra anual de proximidade. Não há imputação.

O último comando apenas confere, sem conectar. Para aplicar no banco configurado:

```powershell
.venv\Scripts\python.exe -B -m backend.povoar_banco --atualizacao-2026 --aplicar
```

Esse modo atualiza SINAN 2026, estações, clima e vínculos numa transação única.
Falha em qualquer componente reverte todos. Faz backup antes das revisões e
confere preservação do cadastro, população, SESA e demais anos SINAN. Repetir
a mesma carga não altera registros. Os hashes INMET/vínculos refletem o conjunto
de pacotes combinado; fora da borda 2025/53, os valores climáticos anteriores
foram preservados. Não há alteração de DDL.

## Consultar previsões

As rotas aceitam `fonte=sesa` (padrão, preservando consultas anteriores) ou
`fonte=sinan`. Para a versão integrada de 2026, use:

- `/modelo?fonte=sinan`: período, origem, estratégia, métricas e versão SINAN.
- `/previsoes?fonte=sinan`: próxima semana após o snapshot, 01–07/11/2026.
- `/previsoes?fonte=sinan&data_inicio=2026-10-25&codigo_municipio=320530`:
  simulação histórica SINAN para Vitória.

SINAN retorna contextos `backtest_2025`, `simulacao_2026` ou
`projecao_apos_snapshot`, com `fim_historico=2026-10-31`. As métricas genéricas
`validacao` e `teste` vêm com `ano_validacao=2024` e `ano_teste=2025`. Os campos
legados `validacao_2023` e `teste_2024` só têm valores no estudo SESA. Datas
posteriores à próxima semana disponível continuam recusadas com 422.
Os exemplos a seguir sem `fonte` pertencem ao estudo SESA original.

Depois de preparar e treinar o ML, inicie ou reinicie a API. Abra
`http://127.0.0.1:8000/docs` e teste:

- `/modelo`: mostra a estratégia efetiva e a avaliação que acompanha a estimativa.
- `/previsoes?data_inicio=2024-02-04&codigo_municipio=320530`: simulação de uma
  semana histórica para Vitória, com observado e previsto separados.
- `/previsoes`: projeta a semana imediatamente seguinte ao snapshot, de
  29/12/2024 a 04/01/2025, semana epidemiológica 1 de 2025. Essa projeção fica
  fora do teste de 2024 e não tem desempenho aferido.

O serviço permite os domingos de início das semanas epidemiológicas de 2024
e somente a semana seguinte ao snapshot. Recusa datas de treino, dias que não
sejam domingo e datas posteriores, inclusive semanas atuais de 2026, com HTTP
422. O campo `contexto` distingue `backtest_2024` e `projecao_apos_snapshot`.
`data_origem` é o sábado anterior ao alvo no protocolo simulado; não comprova
que todos os registros revisados estavam disponíveis naquela data.

Cada resposta inclui modelo, versão, dataset, fonte, referência temporal e
limitações. Por município, informa a última contagem, a estimativa, o observado
(quando existe) e o status. Sem as quatro semanas consecutivas de registros e
clima qualificado, retorna `dados_insuficientes`, motivos e previsão `null`.
Zero explícito continua zero. Não usa o clima nem a contagem do alvo como entrada.
Não calcula taxas futuras usando uma população anual presumida.

Na conferência desta execução, as 2.449 estimativas avaliáveis de 2024
coincidiram com o arquivo do teste salvo. A projeção seguinte tem 52 municípios
elegíveis e 26 sem dados suficientes; todos os 78 aparecem na resposta sem
filtro municipal. A persistência repete a última contagem, sem antecipar
crescimento; não produzimos um ranking de crescimento com essa estratégia.

A API lê `ml/models/atual.json` e abre o dataset identificado na avaliação
daquele modelo, conferindo hashes, protocolo e versões. Não usa automaticamente
outro snapshot preparado mais recentemente. Os artefatos são carregados apenas
no primeiro acesso às rotas de previsão e ficam fixos por processo; reinicie a
API depois de gerar outro experimento. Sem eles, essas rotas retornam HTTP 503
com orientação; `/health` e as consultas existentes continuam disponíveis.

O serviço não consulta nem grava o PostgreSQL para gerar essas respostas.
Cada integrante precisa reproduzir a preparação e o treinamento locais para
usar as previsões. Os dados e modelos gerados continuam fora dos commits.

## Assistente via Groq

O backend implementa function calling local: envia as definições das funções ao
Groq, recebe solicitações da LLM, valida os argumentos, executa consultas de
leitura e devolve os resultados ao modelo para explicação. A chave fica no
backend. A LLM não recebe conexão SQL nem executa comandos ou previsões próprias.

As funções disponíveis resolvem municípios, consultam histórico, comparam cidades,
identificam o modelo, consultam previsões e buscam documentos oficiais. A comparação usa semanas observadas
em comum e calcula totais/diferenças no backend, sem preencher lacunas com zero.
As fontes permanecem separadas. O assistente usa SINAN por padrão; o campo
`fonte` da solicitação permite selecionar SESA e cada consulta registra a fonte
efetiva. As rotas anteriores de previsão mantêm seu padrão SESA.

**Estado atual:** fluxo e ferramentas implementados, com testes simulados e
primeiras respostas reais pelo GPT-OSS 120B no Groq. Estratégia/data do modelo,
previsão de Vitória e comparação Vitória/Vila Velha foram conferidas contra
os resultados do backend. Resultados, falhas e limites da avaliação ficam em
[avaliacao-assistente.md](avaliacao-assistente.md).

Para configurar:

1. Crie ou acesse sua conta no [console Groq](https://console.groq.com/).
2. Confira no Playground o modelo e os limites disponíveis na conta. A configuração
   adotada é `openai/gpt-oss-120b`, servido pelo Groq e com function calling.
3. Crie a chave em [API Keys](https://console.groq.com/keys).
4. Preencha somente o `.env` local e reinicie a API:

```dotenv
GROQ_API_KEY=SUA_CHAVE_GROQ
GROQ_MODEL=openai/gpt-oss-120b
```

O modelo precisa estar habilitado na conta. A chave não deve ser enviada pelo
chat nem copiada para `.env.example`. A configuração desta máquina foi atualizada
preservando a chave e a conexão do banco; outros participantes usam suas próprias chaves.

O planejamento original citava Llama. A documentação atual do Groq informa a
[retirada de Llama 3.1/3.3 dos planos Free e Developer em 16/08/2026](https://console.groq.com/docs/deprecations).
GPT-OSS mantém o provedor Groq e o fluxo de function calling descrito no material
de apoio do professor; a mudança é na família do modelo de linguagem. Não há
fallback automático. O código também admite GPT-OSS 20B e os dois IDs Llama
legados, caso exista acesso Enterprise; os parâmetros específicos de reasoning
são enviados apenas para GPT-OSS.

Abra `/assistente/status`: `configuracao_local_completa` indica somente que os
campos estão preenchidos no formato esperado. Não verifica chave válida, saldo,
permissão, disponibilidade ou qualidade das respostas. Sem configuração,
`POST /assistente` retorna 503 e as consultas existentes continuam funcionando.

Em `http://127.0.0.1:8000/docs`, teste `POST /assistente` com:

Cada execução admitida conta na cota compartilhada e uma chamada real pode
consumir tokens.

```json
{
  "pergunta": "Qual a estratégia do modelo SINAN e até quando vão os dados?",
  "fonte": "sinan"
}
```

A resposta contém `resposta`, `provedor`, `modelo_llm`, `consultas`, `uso` e
`referencias` (vazio quando não há citação documental). Cada consulta
registra nome da ferramenta, argumentos, sucesso e resultado agregado. Isso
permite conferir o texto contra os dados efetivamente retornados. Não garante
automaticamente que toda frase da LLM seja correta; os casos de avaliação estão
em [avaliacao-assistente.md](avaliacao-assistente.md).

O histórico opcional aceita até oito mensagens `user`/`assistant`. O módulo não
armazena conversas no banco. Pergunta, histórico enviado e agregados necessários
compõem as requisições ao Groq; a chave aparece somente na autenticação HTTP.
Dados individuais das fontes, senhas do banco e arquivos locais não entram nas
ferramentas. O ciclo tem limites de rodadas/chamadas e trata falta de acesso,
limite de uso, timeout e respostas incompletas sem repassar o erro bruto do provedor.

A resposta inclui `uso`: tentativas HTTP (`chamadas_api`), quantidade de respostas
com contagem informada (`respostas_com_uso`) e tokens de entrada, saída e total.
As contagens somam somente o uso informado pelo provedor; sem esse dado, tokens
ficam nulos. Erros podem consumir recursos não informados nesse resumo, portanto
o painel Usage do Groq continua sendo a referência para o consumo da conta.
Essa etapa não persiste prompts nem métricas de uso no banco.

Na versão 0.13.1, tabelas são compactadas somente no contexto enviado à LLM;
a API mantém os resultados completos. Mensagens anteriores ficam limitadas
às mais recentes, até 4.000 caracteres. Ano e semanas em texto decimal são
normalizados com validação dos mesmos limites.

Erros do provedor aparecem nos logs com o prefixo `Groq recusou requisicao`,
modelo, status, tentativa, request ID e corpo sanitizado. Erros das ferramentas
usam `Tool argumentos invalidos` ou `Tool dados indisponiveis`. Não habilite
dump de headers, prompts ou do `.env` para investigar uma falha.

Um HTTP 413 indica contexto grande demais; não é tratado como incompatibilidade
do modelo. No caso reproduzido de Vitória em 2024, o pedido anterior de 12.115
tokens excedia o limite de 8.000 da conta. Os dois modelos responderam após
a compactação, conforme a avaliação registrada.

Erros 429 e falhas HTTP transitórias admitem uma nova tentativa por rodada,
respeitando `retry-after` numérico de até cinco segundos. Esperas maiores são
devolvidas como erro controlado, sem repetir antes do prazo. O cliente limita
cada resposta a 2.048 tokens; no GPT-OSS solicita reasoning baixo e não retorna
o raciocínio interno. A disponibilidade e os limites do plano devem ser
conferidos no [console Groq](https://console.groq.com/settings/limits).

Uma falha `tool_use_failed` também admite uma única nova geração, dentro das
mesmas duas tentativas HTTP por rodada. O cliente repete os nomes permitidos
e pode exigir o nome canônico da comparação quando o modelo usa a variação
`compare_municipios`. Não executa nem repassa os argumentos da geração recusada:
a nova resposta ainda passa pelo catálogo e pela validação Pydantic.
O ciclo aceita até cinco rodadas e seis funções por conversa.

Sem consulta válida, o backend só aceita motivos enumerados para recusa ou
esclarecimento e devolve mensagens fixas; texto livre com números continua
bloqueado. Se o GPT-OSS falhar antes de consultar dados, a segunda tentativa
pode usar [JSON Schema estrito](https://console.groq.com/docs/structured-outputs),
sem ferramentas e com no máximo 256 tokens, apenas para classificar o pedido.
A classificação `consulta_necessaria` continua sendo erro de dados não obtidos,
sem autorizar uma resposta factual. A primeira rodada permite escolher entre
consultar funções e responder por esse protocolo de recusa.

O cliente usa HTTPX, já presente nas dependências, conforme o [protocolo oficial
de tool calling](https://console.groq.com/docs/tool-use/local-tool-calling).
A recuperação documental está descrita abaixo. A interface React/Vite integra
o assistente público. A conferência visual e os testes completos de
uso permanecem pendentes. A versão protegida depende da configuração descrita
em “Uso público e cota do assistente” e de sua publicação no Render/Vercel.

## RAG com documentos oficiais

O assistente usa `consultar_documentos` para perguntas conceituais e preventivas
e devolve referências como `[R009]`. O backend fornece título, ano/edição, trecho,
hash do documento e link para a página exata. Estatísticas e estimativas municipais
continuam sendo consultadas pelas funções de dados e de ML.

A base inicial tem **18 trechos de dois documentos do Ministério da Saúde**:

- [Diretrizes de vigilância entomológica e controle vetorial, 2025](https://bvsms.saude.gov.br/bvs/publicacoes/diretrizes_nacionais_arboviroses_urbanas.pdf).
- [Guia de Vigilância em Saúde, volume 2, 6ª edição revisada, 2024](https://bvsms.saude.gov.br/bvs/publicacoes/guia_vigilancia_saude_v2_6edrev.pdf).

Foram selecionadas partes sobre controle mecânico, participação da população,
vetores e conceitos de vigilância. A edição dos documentos permanece explícita;
os trechos não constituem um boletim atual nem um serviço de diagnóstico,
prescrição ou atualização de normas e calendários de vacinação.

`docs/base-documental.json` tem aproximadamente 20 KB e é versionado: os integrantes
recebem os textos necessários ao clonar o repositório. Os PDFs completos ficam
em `data/raw/rag/`, ignorados pelo Git. O catálogo fixa URL, tamanho, SHA-256,
páginas e marcadores de extração, permitindo reproduzir a base.

Os trechos são disponibilizados sob **CC BY-NC-SA 4.0**, conforme as licenças das
obras originais, com atribuição ao Ministério da Saúde. Essa indicação refere-se
ao conteúdo documental; não altera a licença do código do projeto.

Com a API em execução, abra `http://127.0.0.1:8000/docs` e teste primeiro
`GET /documentos` e `GET /documentos/busca`. Essas rotas funcionam localmente,
sem credencial Groq ou conexão ao banco. Depois, em `POST /assistente`, use:

```json
{
  "pergunta": "O que é controle mecânico contra o Aedes? Cite os documentos oficiais.",
  "fonte": "sinan"
}
```

A busca usa TF-IDF de palavras/bigramas e de caracteres, com scikit-learn,
cache em memória e limite de três trechos, priorizando páginas diferentes.
A função da LLM tem limite padrão de dois trechos. A recuperação não consome
tokens; somente as chamadas de geração ao Groq usam a cota da conta.
Não há download de PDFs durante uma pergunta nem chamadas de embeddings externos.

Citações ausentes, IDs não recuperados e links fora das fontes retornadas são
bloqueados. Uma única correção de referências pode ser solicitada com os mesmos
trechos, sem repetir a busca. Sem evidência suficiente, a resposta é uma mensagem
fixa. Esses controles validam a origem das referências; a fidelidade de cada frase
aos trechos ainda precisa ser avaliada. A busca é lexical e pode falhar com sinônimos
ou formulações pouco próximas do texto, como registrado na avaliação.

Para reproduzir ou conferir os trechos a partir dos PDFs:

```powershell
# Baixa apenas PDFs ausentes, verifica os hashes e recompõe a base pequena.
.venv\Scripts\python.exe -B -m pipelines.preparar_rag --baixar

# Com os PDFs já presentes, confere sem modificar a base versionada.
.venv\Scripts\python.exe -B -m pipelines.preparar_rag --conferir
```

Essa preparação usa `pypdf`, incluído no requirements. Um arquivo remoto com hash
diferente é recusado; atualizar a fonte exige revisar o catálogo e os recortes.
Após alterar a base, reinicie a API para recarregar o cache.

## Testes

```powershell
.venv\Scripts\python.exe -B -m pytest -q -p no:cacheprovider
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

Os testes automatizados de banco usam SQLite local e os testes da LLM usam
provedores simulados. A conferência de uma extração real e a avaliação semântica
das respostas ficam registradas nos documentos de avaliação.

O cronograma, as decisões de implementação e o checklist ficam no
[contexto do projeto](contexto-projeto.md).

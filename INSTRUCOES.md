# Publicador Revista Moderna – Itupeva e região (@arevistamoderna)

Guia para qualquer conversa do Claude (ou pessoa) continuar o trabalho.

## Como funciona
- Posts ficam em `fila/` como par de arquivos: `NOME.json` + `NOME.jpg`.
- O robô (`publicar.py`, workflow "Publicar") publica no Instagram e no Facebook via API oficial da Meta.
- Quem aciona o robô: cron-job.org, a cada 5 minutos (chave do GitHub vence em out/2027). Reserva: cron do GitHub.
- Janela: publica de `horario - antecedencia_minutos` (10 min) até `horario + atraso_maximo_horas` (3 h). Fora disso vai para `atrasados/`. Após publicar vai para `publicados/`.
- Pausa de emergência: criar arquivo `PAUSA` na raiz. Token da Meta: segredo `META_TOKEN` (GitHub Secrets; nunca em código ou chat).

## Formato do JSON
```json
{
  "tipo": "feed",
  "imagens": ["NOME.jpg"],
  "legenda": "texto com 5 hashtags, a última #RevistaModerna, e linha de créditos",
  "fonte": "Agência Brasil",
  "foto_credito": "Fotógrafo / Agência",
  "licenca_verificada": false,
  "horario": "2026-11-14T23:50:00-03:00",
  "status": "aprovado"
}
```
- `tipo`: `feed` (1 imagem) ou `carrossel` (2 a 10). Só JPEG, até 8 MB, proporção mínima 4:5.
- `horario` com fuso -03:00. Legenda até 2200 caracteres.
- Rascunhos ficam em `rascunhos/` (sem `horario`). Só vão para `fila/` depois que o dono diz "aprovar" e informa o horário.

## Arte
`python3 -I arte/montar_arte.py FOTO SAIDA.jpg "Linha1|Linha2|Linha3" crop=x0,y0,x1,y1`
Opcionais: `rosto=0.5`, `tamanho=64`, `alinhar=centro`. Saída 1068x1335. Grade diária de horários (BRT): 07:00, 09:30, 11:00, 12:30, 14:00, 15:30, 17:00, 18:30, 20:00, 21:30, 23:00.

## Reels (vídeo)
- `"tipo": "reel"`: na `fila/` vão `NOME.mp4` (vídeo vertical 1080x1920, H.264 + AAC, até 95 MB) + `NOME-capa.jpg` (capa) + `NOME-site.jpg` (1200x800, opcional) + `NOME.json`.
- JSON: `{"tipo":"reel","video":"NOME.mp4","capa":"NOME-capa.jpg","legenda":"...","fonte":"Veículo","foto_credito":"","licenca_verificada":false,"horario":"AAAA-MM-DDTHH:MM:00-03:00","status":"aprovado","site":{"titulo":"...","texto":"...","imagem":"NOME-site.jpg","status":"publish"}}`.
- Instagram: Reels por upload direto (resumable) com `share_to_feed`, capa por `cover_url`. Facebook: Reels da Página (`video_reels`, start/upload/finish). Site: imagem destacada = `site.imagem` (ou a capa) e link "Assista ao vídeo no Instagram".
- O processamento do vídeo pela Meta pode levar alguns minutos; o robô espera até 10 min.
- TikTok continua manual.

## Regras
- Reescrever textos com palavras próprias; creditar foto e fonte; evitar temas sensíveis.
- Não repetir matéria já publicada (ver `publicados/`).
- Aprovação do dono antes de cada post entrar na fila.

## Linha editorial (Itupeva) – baseada no relatório de desempenho de nov/2026
Matérias sobre gente e conquistas tiveram ~5x mais interações que as demais; notícias de Itupeva ~2x as de Jundiaí e região e ~6x as de Brasil e mundo.
- **Todo dia, pelo menos 1 matéria de "gente e conquistas"**: perfil de morador, comerciante ou profissional da cidade, campeão esportivo, formatura, coral/apresentação, concurso/miss, servidor ou personagem conhecido, negócio que abriu. Antes de montar o primeiro rascunho do dia, confira em `publicados/` e `fila/` se já há uma do dia; se não houver, ela é a prioridade.
- **Prioridade geográfica**: 1º Itupeva; 2º Jundiaí e cidades vizinhas (Louveira, Cabreúva, Várzea Paulista, Campo Limpo Paulista, Jarinu) com ângulo útil para quem mora em Itupeva; 3º Brasil e mundo só quando o assunto for muito grande ou afetar diretamente o leitor (no máximo 1 por dia).
- **Pelo menos metade dos posts do dia sobre Itupeva.** Fontes locais primeiro: Prefeitura de Itupeva e Câmara de Itupeva, Conexão Itupeva, A Voz da Região (TV Itupeva), Pop TV, Tribuna de Jundiaí, Jornal da Região; depois as agências e grandes portais.
- **Formato**: para matérias de gente e de cidade, prefira carrossel (capa + 2 a 3 telas) ou Reels quando houver material.
- No rascunho, informe ao dono o enquadramento da matéria (gente e conquistas / Itupeva / região / Brasil e mundo).

## Site (arevistamoderna.com.br – WordPress)
- Todo post aprovado também é publicado direto no site (`site_para_todos: true` em `config.json`), usando a imagem como destaque, com os créditos no fim.
- Para controlar título e texto da matéria, inclua no JSON: `"titulo": "..."` e/ou `"site": {"titulo": "...", "texto": "parágrafos separados por linha em branco", "status": "publish"}`. Sem `site`, o robô monta a matéria a partir da legenda (sem hashtags e sem a linha de créditos).
- Para não ir ao site: `"plataformas": ["instagram", "facebook"]`. Para só o site: `["site"]`. `"status": "draft"` cria rascunho em vez de publicar.
- Segredos: `WP_USUARIO` e `WP_SENHA` (senha de aplicativo do WordPress), nos GitHub Secrets.
- **Imagem do site: só a foto, sem layout, 1200x800.** Gere com `python3 -I arte/foto_site.py FOTO NOME-site.jpg [crop=x0,y0,x1,y1] [rosto=0.5]` e aponte no JSON em `"site": {"imagem": "NOME-site.jpg", ...}` (o arquivo vai junto na `fila/`). Sem `site.imagem`, o robô usa a arte do Instagram.
- **Título da arte:** use um título LONGO e informativo (cerca de 80 a 110 caracteres), SEM "|", e deixe a quebra automática: o script usa fonte 54, margem esquerda 50 e direita 40, até 3 linhas largas, como no modelo do dono.

## Outras contas (ex.: Alto Uruguai)
- O padrão continua sendo Itupeva (`instagram_id`/`pagina_id` do topo do `config.json`).
- Para publicar em outra conta, ponha no JSON do post `"conta": "altouruguai"`. Os IDs ficam em `config.json` → `contas`.
- Uma conta extra publica só nas `plataformas` definidas para ela (Alto Uruguai: só Instagram; nunca vai para o site de Itupeva).
- Cada conta pode ter sua chave: `token_env` em `contas` aponta o Secret (Alto Uruguai: `META_TOKEN_ALTOURUGUAI`, do portfólio "Look do dia"). Sem `token_env`, usa `META_TOKEN`, que precisa ter acesso ao Instagram/Página dessa conta no Gerenciador de Negócios da Meta. Confira rodando o workflow "Teste de conexao Meta".
- **Arte do Alto Uruguai:** `python3 -I arte/montar_arte_altouruguai.py FOTO SAIDA.jpg "Título longo da matéria" crop=x0,y0,x1,y1` (modelo `arte/template_altouruguai.png`, faixa clara, título Anton azul-escuro em maiúsculas e minúsculas, fonte 54, até 3 linhas largas, mesmo tamanho do modelo de Itupeva). Título de 80 a 110 caracteres, sem "|".
- **Alto Uruguai – aprovação obrigatória:** toda matéria vai primeiro para `rascunhos/` (com `"conta": "altouruguai"`). Mostrar arte e legenda ao dono e só mover para `fila/` depois de ele responder "aprovar"/"aprovado". Nunca colocar direto na fila.
- **Legenda do Alto Uruguai:** primeira linha sempre `📲 Siga @revistamoderna.altouruguai e fique por dentro das notícias da região.`, depois uma linha em branco, a matéria (2 parágrafos, o primeiro começando com emoji) e, no fim, `Fonte: <veículo>, com informações de <órgão>. Foto: <crédito>.`

## Baixar foto pelo robô (sem depender do Chrome)
Workflow "Baixar foto" (`.github/workflows/baixar-foto.yml` + `baixar_foto.py`). Disparo por REST:
`gh api -X POST repos/revistamodernaitupeva/publicador-revista-moderna/actions/workflows/baixar-foto.yml/dispatches -f ref=main -f inputs[url]=URL_DA_IMAGEM -f inputs[nome]=nome-do-arquivo`
A imagem vai para `fotos/nome.jpg|png|webp` (aguarde ~1 min e dê `git pull`). Só aceita https dos domínios em `config.json > dominios_foto`, só imagens e até 15 MB.

## Stories automáticos
- `config.json > stories_auto` define as contas e os horários (Alto Uruguai: 09:00, 12:00, 15:00, 19:00 e 22:00).
- A cada rodada, depois de publicar, o workflow roda `stories_auto.py`: até 60 min antes de cada horário, ele pega a matéria de feed mais recente já publicada pela conta (que ainda não virou story nas últimas 24 h), monta a arte vertical 1080x1920 (`arte/montar_story_altouruguai.py`) e coloca na fila/ com `"tipo": "story"`. O `publicar.py` publica no horário (API: media_type=STORIES; sem legenda nem figurinhas).
- Para pausar só os stories, apague a conta de `stories_auto` (ou deixe a lista de horários vazia).

## Buscar notícias pelo robô (sem o computador ligado)
O workflow **Buscar noticias** lê as fontes do Alto Uruguai direto do GitHub, sem depender do Chrome do dono.
- Listas recentes de cada fonte: `gh api -X POST repos/revistamodernaitupeva/publicador-revista-moderna/actions/workflows/buscar-noticias.yml/dispatches -f ref=main -f "inputs[modo]=listas"` → gera `noticias/listas.json` (V Boa Vista, A Rádio Aratiba, B Bom Dia, O O Alto Uruguai, C Rádio Comunidade; título, endereço e, nas fontes WordPress, a data).
- Texto, data e foto de matérias escolhidas: mesmo comando com `-f "inputs[modo]=materias" -f "inputs[urls]=URL1 URL2 ..."` (até 25) → gera `noticias/materias.json`.
- Espere ~1 minuto, faça `git pull` e leia o arquivo. A foto continua sendo baixada pelo workflow **Baixar foto**.
- Só acessa os domínios de `config.json` > `dominios_noticias`.

## Valinhos e Vinhedo (@revistamoderna.valinhosvinhedo)
- Conta `"conta": "valinhosvinhedo"` em `config.json` → `contas` (só Instagram; usa a mesma chave do Alto Uruguai (`META_TOKEN_ALTOURUGUAI`, usuário do sistema "Publicador Alto Uruguai" do portfólio "Look do dia"; o Instagram foi compartilhado como parceiro com o Look do dia)). Instagram ID 17841473757388386 (portfólio "Rev.Moderna Valinhos e Vinhedo"; Página do Facebook "Blogs").
- Mesmo fluxo do Alto Uruguai: rascunho → dono responde "aprovado" → fila. Exceção autorizada pelo dono em 08/12/2026: a tarefa agendada "Materias diarias Valinhos e Vinhedo" (todo dia às 05:57) monta a grade do dia e coloca direto na fila, com "aprovacao": "automatica - rotina diaria autorizada pelo dono".
- Busca: workflow "Buscar noticias" com `-f "inputs[grupo]=valinhosvinhedo"` → `noticias/listas_valinhosvinhedo.json` e `noticias/materias_valinhosvinhedo.json`.
  Fontes: FV Folha de Valinhos, TV Jornal Terceira Visão (jtv.com.br, Valinhos), PF Pé de Figo, PV Prefeitura de Valinhos, JV Jornal de Vinhedo, CV Canal Vinhedo (Canal Estado), PH Prefeitura de Vinhedo, EX Grupo Expresso News.
- Arte: `python3 -I arte/montar_arte_valinhosvinhedo.py FOTO SAIDA.jpg "Título longo" crop=x0,y0,x1,y1` (modelo `arte/template_valinhosvinhedo.png`, por enquanto cópia do Alto Uruguai; troque o PNG para mudar logos/patrocinadores).
- Legenda: primeira linha `📲 Siga @revistamoderna.valinhosvinhedo e fique por dentro das notícias de Valinhos e Vinhedo.`; resto igual ao Alto Uruguai.
- Hashtags (pedido do dono em 09/12/2026, vale para TODAS as publicações da conta, inclusive a rotina diária): depois da linha "Fonte: ...", uma linha em branco e exatamente 5 hashtags, sem acento, na ordem `#RevistaModerna #Tema1 #Tema2 #RegiaoDeCampinas #Cidade`. A última é sempre a cidade da matéria: `#Valinhos` ou `#Vinhedo` (se falar das duas, a cidade principal do assunto). Ex.: `#RevistaModerna #Saude #Vacinacao #RegiaoDeCampinas #Valinhos`.
- Rotina diária (pedido do dono em 23/12/2026, por causa do erro 2207051): 2 posts por dia, 12:30 (Reel) e 18:00 (estático, também no site), 1 de Valinhos e 1 de Vinhedo. Vale sobre qualquer grade maior citada neste arquivo; só aumentar a pedido dele.
- Grade antiga: 12 posts/dia (07:00 a 23:30, a cada 90 min), alternando Valinhos e Vinhedo e sem repetir fonte em seguida. Os jornais repetem comunicados das prefeituras: cada assunto entra uma vez só.
- Stories automáticos: para ligar, acrescente `"valinhosvinhedo": [...]` em `stories_auto` (o @ vem de `contas.valinhosvinhedo.perfil`).

## Cajamar (@revistamoderna.cajamar) – criado em 22/12/2026
- Conta `"conta": "cajamar"` em `config.json` → `contas` (só Instagram; nunca vai para o site nem para as outras contas). Usa a mesma chave do Alto Uruguai (`META_TOKEN_ALTOURUGUAI`, usuário do sistema "Publicador Alto Uruguai", portfólio "Look do dia"): o Instagram pertence ao próprio Look do dia desde 22/12/2026, com acesso de Conteúdo para o Publicador. Instagram ID 17841423116518224.
- Fluxo: rascunho → dono responde "postar"/"aprovado" → fila. Exceção autorizada pelo dono em 22/12/2026: a tarefa agendada "Materias diarias Cajamar" (todo dia às 05:37) monta 4 posts por dia (08:00, 13:30, 18:30 e 21:00) e coloca direto na fila. Horários escolhidos para ficar a 30 min ou mais dos posts de Valinhos e do Alto Uruguai, que usam a mesma chave. Se houver erro 2207051 nas últimas 24 h ou `PAUSA_cajamar`, ela não enfileira nada e avisa o dono. Subir para 6 e depois 8 só a pedido dele e com a conta estável.
- Busca: workflow "Buscar noticias" com `-f "inputs[grupo]=cajamar"` → `noticias/listas_cajamar.json` e `noticias/materias_cajamar.json`.
  Fontes: PCJ Prefeitura de Cajamar, DR Destaque Regional, MR Metrópole Regional, CG Cajamar Gerais (só o que for de Cajamar e região), RN RNews, JRG Jornal da Região, TCJ Tribuna de Jundiaí – Cajamar, PFR Prefeitura de Franco da Rocha. Reserva: DO Jornal Digital da Região Oeste, SPC Agência SP, PI Jornal Primeira Impressão.
  Faltando assunto, o dono autorizou (22/12/2026) procurar em outros sites e perfis da região (WebSearch/WebFetch). Perfis do Instagram (@cajamardicas, @emcajamar, @clickportaloficial, @caieirasaquisefala) servem só como ideia de pauta: confirmar o fato em outra fonte.
  Sem leitura pelo robô: Câmara de Cajamar (404), Portal Notícia 360 e Prefeitura de Caieiras.
- O Metrópole Regional já publicou título com o texto de outra matéria: confira se título e texto combinam.
- Arte: `python3 -I arte/montar_arte_cajamar.py FOTO SAIDA.jpg "Título longo" crop=x0,y0,x1,y1` (modelo `arte/template_cajamar.png`, por enquanto cópia de Valinhos e Vinhedo). Título de 80 a 110 caracteres, sem "|"; crop com proporção 1,25. Fotos: seguir "Direitos autorais" em "Regras da Meta".
- Legenda: primeira linha `📲 Siga @revistamoderna.cajamar e fique por dentro das notícias de Cajamar.`; linha em branco; emoji e parágrafo com os fatos; segundo parágrafo com detalhes; `Fonte: ... Foto: ...`; linha em branco; exatamente 5 hashtags sem acento: `#RevistaModerna #Tema1 #Tema2 #GrandeSaoPaulo #Cidade` (a última é a cidade da matéria, ex.: `#Cajamar`, `#FrancoDaRocha`).
- Conteúdo: pular política, partidos, editais e propaganda. Crime e acidente só sem imagem explícita, com "suspeito" e sem nome que a polícia não divulgou. Nunca identificar menores (em situação negativa) nem vítimas de crime sexual; nunca foto de pessoa pública. Não repetir assunto de `publicados/`, `fila/`, `atrasados/` ou `rascunhos/`, nem o mesmo release por duas fontes.
- Nome dos arquivos: `AAAA-MM-DD-HHMM-cajamar-assunto`. Stories automáticos: desligados.
- **Comparação de duplicatas (22/12/2026):** nas contas da chave do Alto Uruguai a Meta grava a legenda sem o "@" das menções. O `achar_ja_publicado` agora ignora o "@"; antes não reconhecia o post já publicado e o mandava para `atrasados/` como falha (aconteceu em Valinhos e Vinhedo). Se o erro 2207051 vier mas o post tiver saído, ele vai para `publicados/` com `resultado.instagram.aviso`: avisar o dono.
- **Suspeita de spam (erro 2207051):** com `"parar_em_spam": true`, o robô não tenta de novo, manda o post para `atrasados/` (status `suspeita_spam`) e cria `PAUSA_cajamar` na raiz, que pausa só esta conta. Conferir no perfil se o post saiu, avisar o dono e só apagar o arquivo com o aval dele. (Um arquivo `PAUSA_<conta>` pausa qualquer conta extra.)

## Colunista (regra do dono, 09/12/2026)
Quando o texto enviado pelo dono COMEÇAR com a palavra "Colunista" (ex.: "Colunista Aline Rizzo: ..."), a arte usa o layout de colunista, e não o layout comum:
- Script: `cd arte; python3 -I montar_arte_colunista.py FOTO SAIDA.jpg "Nome do colunista" "Título da coluna" [rosto=0.30] [titulo_tamanho=56]` (template_colunista.png, 1068x1337 → saída 1068x1335).
- FOTO = retrato do colunista enviado pelo dono (sem retrato, peça a foto). A faixa branca sai como "Por NOME | Colunista" e o título da coluna fica no bloco roxo (até 3 linhas); o rodapé de patrocinadores NÃO existe nesse layout.
- Imagem do site: `python3 -I foto_site.py FOTO SAIDA-site.jpg rosto=0.30`.
- TEXTO DO COLUNISTA: NÃO ALTERAR EM NADA (regra do dono, 09/12/2026). Use exatamente o texto enviado, na 1ª pessoa, sem reescrever em 3ª pessoa, sem corrigir estilo, sem cortar, sem acrescentar emojis, pergunta final ou conclusões. Só o necessário para publicar: a linha "Siga: @arevistamoderna" no início, 5 hashtags (a última #RevistaModerna) no fim. NÃO coloque linha "Fonte:" nem "Texto de Revista Moderna" em post de colunista (regra do dono, 09/12/2026; vale também para o texto do site e o campo "fonte" do JSON, que fica com o nome do colunista). Colaboração do Instagram (`"colaboradores": ["perfil"]`) quando o dono informar o perfil. Erros evidentes de digitação: não corrija, apenas avise o dono. A mesma regra vale para o título da arte (usar o título enviado) e para o texto do site. Mostre arte + legenda e espere "postar"/"agendar".

## Layout com Invictus Barbearia (regra do dono, 12/12/2026)
O rodapé do template passou a ter a Invictus Barbearia no lugar do último "SUA MARCA AQUI" (arte/template.png e arte/template_colunista.png). Backup do anterior fora do repositório. Posts já na fila não são refeitos; os próximos usam o novo layout automaticamente.

## Revista Moderna Itupeva – perfil @revistamodernaitupeva (pedido do dono em 12/12/2026)
- Segunda conta de Itupeva, com o MESMO fluxo, layout (`arte/template.png`, `montar_arte.py`, `foto_site.py`) e linha editorial da @arevistamoderna. No JSON do post: `"conta": "revistamodernaitupeva"`.
- **Publica no Instagram e no site arevistamoderna.com.br** (`plataformas: ["instagram", "site"]`, pedido do dono em 13/12/2026; mesmo site e mesmos Secrets WP_USUARIO/WP_SENHA da Itupeva). Sem bloco `site` no JSON, o robô monta a matéria a partir da legenda. Facebook pronto para ligar:
  - Facebook: preencher `pagina_id` da conta (o workflow "Descobrir contas Meta" grava a Página encontrada em `pagina_id_encontrada`) e acrescentar `"facebook"` em `plataformas`.
  - Site: preencher `site_url` e criar os Secrets `WP_USUARIO_ITUPEVA2`/`WP_SENHA_ITUPEVA2` (senha de aplicativo do WordPress); para usar o mesmo site da Itupeva, apague `wp_usuario_env`/`wp_senha_env` e deixe `site_url` vazio. Depois acrescente `"site"` em `plataformas`. Os posts já trazem o bloco `site` pronto.
- **Acesso da Meta: liberado em 13/12/2026** (perfil do portfólio "Claudio Juninho Braghini's Business", compartilhado como parceiro com o portfólio Revista Moderna Itupeva e atribuído ao Publicador; instagram_id 17841402372000934). Histórico: antes nenhuma chave enxergava o perfil. O perfil precisa ser Profissional (Empresa ou Criador de conteúdo), estar ligado a uma Página do Facebook e ser atribuído ao usuário do sistema "Publicador" (chave `META_TOKEN`) no Gerenciador de Negócios, com permissão de publicar conteúdo. Depois, altere `pedidos/contas.json` (mude o "t"): o workflow "Descobrir contas Meta" lista o que cada chave enxerga em `relatorio/contas_meta.json` e **preenche sozinho** o `instagram_id` (e `token_env`, se for outra chave).
- Legenda: igual à da Itupeva, mas a primeira linha é `Siga: @revistamodernaitupeva`.
- Nome dos arquivos: `AAAA-MM-DD-HHMM-itupeva2-assunto`.
- Grade: 07:30, 13:00, 19:30 e 22:30 (meia hora depois da @arevistamoderna). **Assuntos diferentes dos da @arevistamoderna no mesmo dia e no dia anterior:** a Meta reduz o alcance de conteúdo repetido/não original entre contas.

## Fontes da busca – grupo itupeva (atualizado em 12/12/2026)

FONTES INDICADAS PELO DONO (23/12/2026) – perfis do Instagram para PAUTAS (somente como pista de assunto):
- @jardimsantagertrudes.oficial (https://www.instagram.com/jardimsantagertrudes.oficial)
- @regiaodoretiro (https://www.instagram.com/regiaodoretiro)
Uso: a rotina e o robô NÃO conseguem abrir o Instagram (robots_disallowed / bloqueio), então estes perfis entram na busca por WebSearch ("Jardim Santa Gertrudes", "Região do Retiro" + assunto, Itupeva/Jundiaí) e quando o dono mandar print, texto ou link de um post específico. Nunca repostar arte, vídeo ou foto desses perfis (regra da Meta: sem foto de rede social); confirmar o fato em outra fonte pública quando possível, reescrever com palavras próprias, usar foto própria/da prefeitura/jornal ou Commons e creditar o perfil na legenda ("Informação: @perfil") quando ele for a única fonte.
Testadas pelo robô em 12/12/2026 (ok): J Prefeitura de Jundiaí · TI Tribuna–Itupeva · T Tribuna geral · JJ Jornal de Jundiaí (Sampi; corrigido) · LV Louveira · G Agência Brasil · TE Tribuna–Empreenda (perfis de gente e negócios) · TV Tribuna–Vagas e concursos · TLV/TVP/TCL/TJA Tribuna–Louveira, Várzea Paulista, Campo Limpo Paulista e Jarinu · G1 g1 Sorocaba e Jundiaí (RSS; **só texto, foto do g1 nunca**) · SP Agência SP (Governo do Estado: serviços, vagas, Poupatempo, operações de feriado) · PC Portal da Cidade Cabreúva · PT Pop TV (muito conteúdo policial: usar só serviço, gente e cidade). Bloqueadas ao robô (403): P Prefeitura de Itupeva, CB Cabreúva, Campo Limpo e Jarinu → usar WebSearch/WebFetch. Sem site acessível: Conexão Itupeva, A Voz da Região, Câmara de Itupeva, Jornal Expressão.

## O que dá engajamento (relatório de métricas até 07/12/2026, 107 posts da @arevistamoderna)
- **Perfis de gente da região** (empreendedor, profissional, criador de conteúdo, "conheça a trajetória de…") tiveram de 85 a 187 interações, contra 0 a 5 da média. Prioridade máxima; fonte TE e material enviado pelo dono/leitores.
- Depois: **conquistas** (campeão, formatura, coral, concurso), **Itupeva crescendo** (população, empresas e lojas novas, vagas de emprego), **mudanças que afetam o bolso/rotina** (leis, escala, feriado, o que abre e fecha), **Natal e eventos gratuitos com data**.
- Fontes por média de interações: Divulgação/perfis enviados > A Voz da Região > Pop TV > Prefeitura de Itupeva > Conexão Itupeva > Jornal da Região > Tribuna > Agência Brasil > Prefeitura de Jundiaí (quase zero). Brasil/mundo e releases institucionais de Jundiaí rendem pouco.
- Título e primeira linha da legenda com o nome do lugar/pessoa e o benefício concreto (o quê, quando, onde, quanto).

## Regras da Meta (valem para todas as contas)
- **Conteúdo original:** sempre reescrever com palavras próprias e arte própria; nunca repostar arte, vídeo ou foto de outro perfil/veículo com marca d'água. Repetir o mesmo post em várias contas reduz o alcance.
- **Nada de isca de engajamento** ("comente SIM", "marque 3 amigos", "curta se concorda", "compartilhe para ganhar"): a Meta rebaixa esses posts. A pergunta final deve ser sobre o assunto (opinião ou experiência).
- **Sem título enganoso** (caça-clique) e sem informação não confirmada; corrigir erro rapidamente.
- **Direitos autorais:** só fotos da própria fonte oficial, Agência Brasil ou Wikimedia Commons com licença; nunca Reuters/AFP/Getty, g1, redes sociais ou fotos de pessoas públicas.
- **Conteúdo sensível:** sem violência gráfica, corpos, menores identificados em situação negativa, suicídio, violência sexual; crime só com fonte oficial e sem expor suspeito.
- **Conteúdo pago** (empresa que pagou pelo post): usar o rótulo de parceria paga do Instagram; nunca apresentar publicidade como notícia.
- 3 a 5 hashtags relevantes (o padrão da casa é 5). Sem hashtags genéricas em massa.

## Troca de Páginas do Facebook (13/12/2026)
- Página **Revista Moderna - Itupeva e região** (1048345461884189) → ligada ao **@revistamodernaitupeva**. Posts dele saem em Instagram + Facebook + site.
- **@arevistamoderna** (conta padrão, sem campo "conta") → ligado à Página **Revista Moderninha** (464166133630381, do portfólio Claudio Juninho Braghini's Business, compartilhada como parceira com o portfólio Revista Moderna Itupeva e atribuída ao Publicador) e, por pedido do dono (13/12/2026, 01:14), **publica também no Facebook da Revista Moderninha**: `pagina_id` do topo = 464166133630381. Posts dele saem em Instagram + Facebook Revista Moderninha + site. (Para tirar o Facebook dele de novo: `"facebook_padrao": false`.)
- Para publicar algo na Página Revista Moderna - Itupeva e região, use `"conta": "revistamodernaitupeva"` (com `"plataformas": ["facebook"]` se for só Facebook).
- Atenção: uma Página só aceita um Instagram ligado. Se o @revistamoderninha precisar da Página Revista Moderninha, o @arevistamoderna precisa de outra Página (senão o robô deixa de enxergá-lo).

## Colaboração @arevistamoderna (pedido do dono em 13/12/2026)
- Todo post do @revistamodernaitupeva (feed, carrossel e Reels; story não aceita) sai com **@arevistamoderna como colaborador**: `config.json > contas > revistamodernaitupeva > "colaboradores_padrao": ["arevistamoderna"]`. Não precisa pôr nada no JSON do post. Para um post sair SEM colaboração, use `"colaboradores": []` no JSON; para outro colaborador, `"colaboradores": ["perfil"]` (até 3).
- O robô tenta aceitar o convite sozinho pelo @arevistamoderna (endpoint collaboration_invites). O resultado fica em publicados/ → resultado.instagram.colaboracao. Se aparecer "aceitar no app", o dono aceita o convite no app do Instagram do @arevistamoderna (notificações / Atividade).
- Se a Meta recusar o convite na criação, o post sai sem colaborador (não trava a publicação).

## Carrossel: tarja em todas as fotos (pedido do dono em 13/12/2026)
- Em carrosséis, TODAS as telas levam a tarja da Revista Moderna (faixa azul com título, logo e patrocinadores), não só a capa. Monte cada tela com `arte/montar_arte.py` e um título próprio de 80 a 110 caracteres que resuma aquela parte da matéria (ex.: a história de cada pessoa). Nada de telas só com foto ou com faixa improvisada.

## Stories fixos do @arevistamoderna (regra do dono, 19/12/2026)
- 3 stories por dia, automáticos e fixos, às **10:00, 15:00 e 21:00** (`config.json > stories_auto > arevistamoderna`).
- A conta "arevistamoderna" é a conta padrão: posts SEM o campo `conta`. O `stories_auto.py` usa a matéria de feed ou carrossel (capa) mais recente já publicada pela conta nas últimas 24 h que ainda não virou story, monta a arte 1080x1920 e enfileira `"tipo": "story"` (só Instagram, sem o campo `conta`).
- Para pausar: apague a chave "arevistamoderna" de `stories_auto`. Para mudar horários: edite a lista.

- REGRA DO DONO (21/12/2026): todo post com tag Conheça leva, além do colaborador da pessoa, "revistamodernaitupeva" em colaboradores.

REGRA DO DONO (21/12/2026 20:00): nas matérias, evitar post sem foto. Só fazer arte sem foto (fundo_texto) se a matéria for muito boa para o momento E não houver nenhuma opção de foto (artigo, usuário ou Commons creditado).

REGRA DO DONO (22/12/2026 15:20) – REPORTAGEM ESPECIAL SEMANAL (@revistamodernaitupeva): sempre sobre algo POSITIVO para a cidade de Itupeva (conquistas, empregos, investimentos, obras entregues, serviços novos, gente e iniciativas locais). Nada de tema negativo, polêmico ou político-partidário. Tom jornalístico, só fatos confirmados em 2 ou mais fontes públicas, foto obrigatória (Prefeitura/jornal local/Commons com crédito), texto de 6 a 8 parágrafos no site e arte única ou carrossel. A rotina diária (trig do @revistamodernaitupeva) deve ler esta regra: toda terça-feira um dos 6 horários (preferência 19:30) é a reportagem especial.

### Valinhos e Vinhedo no site (22/12/2026)
- A conta `valinhosvinhedo` publica tambem no site arevistamoderna.com.br, categoria "Valinhos / Vinhedo" (ID 59, `contas.valinhosvinhedo.site_categorias`). Usa as credenciais padrao (WP_USUARIO/WP_SENHA).
- Todo post leva `"plataformas": ["instagram","site"]` e o bloco `site` {titulo curto sem emoji, texto com 3 a 5 paragrafos jornalisticos sem hashtags nem "Siga", terminando em "Fonte: VEICULO | Texto de Revista Moderna", imagem NOME-site.jpg, status "publish", tags ["Valinhos"] ou ["Vinhedo"]}. A foto do site sai de `arte/foto_site.py FOTO NOME-site.jpg crop=...` (1200x800, so a foto).
- Se o Instagram estiver bloqueado, um post so de site usa `"plataformas": ["site"]`.

REGRA DO DONO (23/12/2026 07:19): texto enviado pelo dono SEMPRE é reescrito com palavras próprias (mantendo os fatos), a não ser que ele peça expressamente para não mudar. Toda vez que montar um rascunho, MANDAR NA CONVERSA o texto completo (legenda e texto do site) para ele ver, não só a arte.

FONTES EXTRAS DE PAUTA (23/12/2026, pedido do dono): além das listas do robô, incluir nas buscas de matérias os perfis do Instagram @jardimsantagertrudes.oficial e @regiaodoretiro (Jardim Santa Gertrudes e Região do Retiro, Jundiaí). O robô do GitHub não lê Instagram: conferir esses perfis pelo navegador (Claude in Chrome) a cada busca, olhar os posts das últimas 24h, escolher o que for notícia/serviço/gente e checar duplicata. Foto: só a do post se o perfil for a própria fonte e o dono autorizar, senão pedir foto ao usuário. Fonte na legenda: nome do perfil.

- 23/12 21:30: a linha "Siga:" da legenda é SEMPRE @arevistamoderna, mesmo nos posts que saem pela conta @revistamodernaitupeva.

- 25/12 15:14: enquete do colunista virtual 'Moderno (IA)': o rosto vencedor foi o número 1, o ROBÔ (roxo e branco, antena laranja). É o rosto oficial da coluna.

## Coluna semanal do Moderno (IA) (autorizada pelo dono em 25/12/2026, sem aprovação)
- Toda QUINTA-FEIRA às 19:30, conta revistamodernaitupeva, Instagram + site, colab @arevistamoderna, vai direto para a fila.
- Rosto oficial: robô, arquivo arte/colunistas/moderno-robo.jpg. Arte: `cd arte; python3 -I montar_arte_colunista.py colunistas/moderno-robo.jpg /tmp/NOME.jpg "Moderno (IA)" "Título da coluna" rosto=0.30` (deixar o espaço roxo vazio embaixo para o adesivo de enquete) e foto_site.py/imagem simples para o site.
- Modelo: rascunho publicado em 25/12/2026 (itupeva2-colunista-moderno-itupeva-cresceu...). Texto em 1ª pessoa do Moderno, assume ser IA, dados checados em fontes públicas, opinião leve sobre tema positivo/útil de Itupeva, pergunta aberta no fim. Sem política partidária.
- Legenda: "Siga: @arevistamoderna", aviso "Coluna escrita por inteligência artificial, com dados checados pela redação.", 5 hashtags (última #RevistaModerna).

## Coluna do Pop (IA) – colunista virtual de famosos (aprovada pelo dono em 25/12/2026)
- Mascote: estrela amarela de óculos escuros (arte/colunistas/pop-estrela.jpg). Arte: montar_arte_colunista.py colunistas/pop-estrela.jpg SAIDA "Pop (IA)" "Título" rosto=0.45.
- Frequência: a de 26/12 11:30 está mantida; as próximas toda SEXTA às 19:30 (ajustado pelo dono em 25/12/2026; substitui o post normal das 19:30; rotina, sem aprovação, a partir de 01/01/2027).
- Tema: famosos com ligação com Itupeva, Jundiaí e vizinhas (shows, estreias, prêmios), só fatos confirmados em fonte oficial/veículo. Sem fofoca, relacionamento, saúde, processo, polêmica; sem foto de famoso copiada da web; aviso de IA na legenda. Primeira coluna: sábado 26/12 11:30 (Atitude 67 no Réveillon do Wet'n Wild).

## Segunda das Vagas (autorizada pelo dono em 25/12/2026, sem aprovação)
- Toda SEGUNDA-FEIRA às 07:30 (substitui o post normal desse horário), conta revistamodernaitupeva, Instagram + site, colab @arevistamoderna. Primeira edição: 28/12/2026.
- Formato: carrossel de 4 a 6 telas feito com fundo_texto.py (tema verde) + montar_arte.py (tarja em todas as telas). CAPA OFICIAL (escolhida pelo dono em 25/12/2026): placa "HÁ VAGAS" (arte/colunistas/ha-vagas.png, fundo transparente) centralizada sobre o fundo verde (fundo_texto.py com kicker "SEGUNDA DAS VAGAS" e sem destaque/etiqueta), com o total de vagas em Anton branca (120 px) e "EM JUNDIAÍ E REGIÃO" em amarelo (44 px) logo abaixo; veja o modelo em rascunhos/; telas por área (comércio, indústria, serviços, administração) com empresa, função, nº de vagas e salário quando divulgado; última tela "como se candidatar" com prazos.
- Fontes: Prefeitura de Jundiaí (Jundiaí Empreendedora, negocios.jundiai.sp.gov.br), PAT Jundiaí/Cabreúva/Louveira/Itupeva, Tribuna de Jundiaí (seção Empregos), Jundiaí Online, concursos e inscrições da Prefeitura de Itupeva e do CIEE. Priorizar vagas de Itupeva; depois vizinhas. Só vaga confirmada, com prazo ainda válido no dia; nada de vaga que cobre dinheiro do candidato nem esquema suspeito.
- Modelo: rascunhos/2026-12-28-0730-itupeva2-segunda-das-vagas-modelo (dados de 21/12; a rotina de 28/12 refaz com dados novos).

- ATUALIZAÇÃO 25/12/2026 15:38 (PREVALECE sobre a regra da capa acima e sobre o prompt da rotina): a CAPA da Segunda das Vagas é a FOTO da carteira de trabalho enviada pelo dono (arte/colunistas/capa-vagas.jpg, crop=150,0,985,666), montada com montar_arte.py e título "SEGUNDA DAS VAGAS: ... (total de vagas) ...". Usar sempre essa foto na capa; as demais telas seguem com fundo_texto verde + tarja. A placa HÁ VAGAS (ha-vagas.png) fica só como alternativa.

## Colunas Bola (IA) e Bolso (IA) (definidas pelo dono em 25/12/2026, rotina sem aprovação)
- BOLA (IA), colunista virtual de ESPORTES: toda SEGUNDA às 19:30 (substitui o post normal desse horário; a Segunda das Vagas fica às 07:30). Mascote: bola de futebol sorridente (arte/colunistas/bola-mascote.jpg). Tema: esporte de Itupeva e região (atletas, campeonatos, corridas, conquistas); fatos de fonte oficial/veículo; sem foto de atleta sem autorização; tom positivo. Modelo: itupeva2-colunista-bola-corridas-itupeva-2026.
- BOLSO (IA), colunista virtual de DINHEIRO E DIREITOS: toda QUARTA às 19:30 (substitui o post normal). Mascote: carteira verde com olhos de moeda (arte/colunistas/bolso-mascote.jpg). Tema: explicações úteis (salário mínimo, MEI, INSS, FGTS, Procon, Pix, golpes, prazos da Prefeitura) só com fonte oficial; NUNCA conselho de investimento nem promessa de ganho; aviso "Não é aconselhamento financeiro". Modelo: itupeva2-colunista-bolso-salario-minimo-2027.
- Arte (ambos): cd arte; python3 -I montar_arte_colunista.py colunistas/ARQUIVO.jpg /tmp/NOME.jpg "Bola (IA)" ou "Bolso (IA)" "Título" rosto=0.5; site: foto_site.py do mascote. Legenda com "Siga: @arevistamoderna", aviso de IA, colab @arevistamoderna, 5 hashtags (última #RevistaModerna).

## REGRA DO DONO (25/12/2026): matéria sempre atualizada
Toda coluna e todo quadro fixo (Bola, Bolso, Moderno, Pop, Vagas, reportagem especial) deve sair com dados ATUAIS no dia da publicação. Se a coluna foi agendada com antecedência, confira as fontes de novo na manhã do dia (ou 1 dia antes) e, se algo mudou (ex.: decreto do salário mínimo publicado, nova edição/resultado, prazo vencido), corrija legenda e texto do site na fila antes do horário.

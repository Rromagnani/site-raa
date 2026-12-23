# Newsletter semanal — manual editorial

Uma edição por semana, publicada aos domingos às 20h (horário de Brasília). Este é o roteiro seguido a cada edição.

## 1. Escolher o tema

- **Público-alvo: sempre a empresa** (decisão do Roberto, 10/12/2026). A newsletter fala com
  sócios, administradores e gestores — nunca com a pessoa física. O tema é sempre de
  **direito empresarial em sentido amplo**: societário (sócios, contrato social, holding,
  recuperação e falência), trabalhista pelo lado do empregador, tributário da empresa,
  contratos empresariais, cobrança e recuperação de crédito, LGPD,
  compliance, licitações, responsabilidade de sócios e administradores.
- **Direito do consumidor nunca entra**, nem pelo lado da empresa fornecedora (decisão do
  Roberto, 23/12/2026).
- **Fora de pauta:** família, sucessões e heranças de pessoa física, regime de bens,
  INSS e IR de pessoa física — salvo quando o ângulo for o da empresa (ex.:
  sucessão na empresa familiar, planejamento patrimonial dos sócios).
- Partir das notícias da semana (`public/dados.json`, gerado pelo `build.py`) e das
  decisões do STF, STJ, TST e CARF, além de leis, reformas e normas da Receita e do
  Ministério do Trabalho dos últimos 7 dias.
- Preferir o assunto que **mais afeta o caixa, o risco ou a rotina das empresas**,
  variando as áreas de uma edição para outra. Mesmo quando o tema também interessa ao
  trabalhador, o texto é escrito do ponto de vista da empresa.
- Evitar: matéria criminal, política partidária, casos envolvendo pessoas famosas, e
  temas já tratados nas últimas 8 edições.
- Priorizar decisões **já tomadas** (julgamento concluído, tese fixada, lei publicada),
  em vez de julgamentos só iniciados.

## 2. Apurar

- Confirmar os fatos em **pelo menos duas fontes**, de preferência o próprio tribunal
  mais um veículo jurídico (Migalhas, Conjur, JOTA).
- Anotar o número do processo, a data, o placar e o que foi decidido. Na dúvida,
  não afirmar.
- No máximo uma citação curta (menos de 15 palavras) de cada fonte, entre aspas e com
  autoria. O restante é escrito com palavras próprias.

## 3. Escrever: linguagem humanizada, sem juridiquês

- Abrir com uma situação real da empresa (o sócio, o gestor, o RH, o financeiro), não com o número da lei.
- Frases curtas. Termo técnico só se for indispensável, e explicado na hora.
- Estrutura sugerida (subtítulos em forma de pergunta ou frase simples):
  1. Abertura humana (2 parágrafos)
  2. O que foi decidido, em poucas palavras (lista de 3 a 5 itens)
  3. Por que isso importa
  4. Perguntas práticas (“E quem já…?”, “Quando começa a valer?”)
  5. O que a empresa deve fazer agora (cuidados, prazos, riscos)
  6. Em resumo (um destaque `>`)
  7. Fontes (links)
- Entre 700 e 1.100 palavras (4 a 6 minutos de leitura).
- Tom informativo, sem promessas de resultado e sem oferta de serviços, conforme as
  regras de publicidade da OAB (Provimento 205/2021).

## 4. Imagens

- De 4 a 5 fotos por edição, **ligadas ao tema** de cada trecho.
- Só fotos gratuitas do Unsplash (nunca as marcadas como “Unsplash+”/premium).
- Salvar em `static/img/newsletter/AAAA-MM-DD-N.webp` (1400 px, WebP) e registrar a
  origem em `static/img/newsletter/CREDITOS.json`.
- A primeira foto do texto vira a capa da edição.

## 5. Formato do arquivo

`content/newsletter/AAAA-MM-DD.md` (data da publicação):

```
# Título curto e humano
Resumo: uma ou duas frases que aparecem no card e no topo da edição.
Área: Trabalhista

![descrição da foto](AAAA-MM-DD-1.webp)

Texto…

## Subtítulo
- item com **destaque**
> Frase de destaque
[texto do link](https://…)
```

## 6. Publicar

1. `python3 build.py` e conferir a edição no navegador (capa, fotos, links).
2. Incluir também `content/videos_duracao.json` (durações dos vídeos, atualizadas pelo build local).
3. Commit com a mensagem `Newsletter AAAA-MM-DD: <tema>` e `git push`. O GitHub
   Actions publica o site em seguida.

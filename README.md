# Tech Tips do Theo (@tech_tips.br)

Robô de afiliados de **tecnologia** (AliExpress + Shopee) apresentado pelo **Theo**, personagem criado por IA.
Três vezes por dia (08:43, 13:43 e 20:43, horário de Brasília) ele:

1. busca os eletrônicos e gadgets mais vendidos (AliExpress: Eletrônicos, Informática e Celulares; Shopee: buscas por fone, carregador, smartwatch, mouse, ring light etc.);
2. descarta o que não é tecnologia, marcas/réplicas, TV box/IPTV e itens arriscados;
3. gera o vídeo vertical com a voz masculina do Theo (gancho, preço, prova social, **Dica do Theo** e chamada final);
4. publica o Reels (e Story) no Instagram **@tech_tips.br** e atualiza a vitrine "link na bio";
5. se configurado, também publica no YouTube Shorts e manda rascunho ao TikTok.

É separado do robô da Bia e da Nina: outro repositório, outras contas, outros horários.

## Passo a passo

### 1. Instagram @tech_tips.br como conta profissional
No app do Instagram, entre na conta tech_tips.br → Configurações → **Tipo de conta e ferramentas** → **Mudar para conta profissional** → Criador de conteúdo (categoria: Ciência e tecnologia / Blog pessoal).

### 2. Token do Instagram (mesmo app da Meta da Bia)
1. Abra https://developers.facebook.com/apps/ e entre no app que você já usa para a Bia.
2. Menu **Instagram** → **Configuração da API com login do Instagram** → em "Gerar tokens de acesso" clique em **Adicionar conta** e entre com a tech_tips.br.
   - Se o app estiver em modo de desenvolvimento, antes adicione a conta como testadora: **Funções do app → Funções → Adicionar pessoas → Testador do Instagram** (usuário tech_tips.br) e aceite o convite em https://www.instagram.com/accounts/manage_access/ (aba "Convites de testador").
3. Clique em **Gerar token** ao lado da tech_tips.br e copie. Esse é o `IG_TOKEN`.

### 3. Criar o repositório no GitHub (conta Biacolorim)
1. https://github.com/new → nome **tech-tips-theo** → **Public** → Create repository.
2. https://github.com/Biacolorim/tech-tips-theo/upload/main → arraste **todo o conteúdo** desta pasta → Commit changes.
3. Agendamentos: abra https://github.com/Biacolorim/tech-tips-theo/new/main, digite no nome `.github/workflows/videos-diarios.yml` e cole o conteúdo de `workflows para colar/videos-diarios.yml.txt` → Commit. Repita com `.github/workflows/renovar-token-instagram.yml` e o arquivo `renovar-token-instagram.yml.txt`.

### 4. Ligar o site (vitrine)
https://github.com/Biacolorim/tech-tips-theo/settings/pages → em **Source** escolha **GitHub Actions**.
A vitrine ficará em https://biacolorim.github.io/tech-tips-theo/ — coloque esse link na bio da @tech_tips.br.

### 5. Segredos
https://github.com/Biacolorim/tech-tips-theo/settings/secrets/actions → **New repository secret** para cada um:

| Segredo | De onde vem |
|---|---|
| `ALI_APP_KEY` / `ALI_APP_SECRET` | os mesmos da Bia (console: https://openservice.aliexpress.com) |
| `ALI_TRACKING_ID` | recomendo criar um novo, ex. `techtips`, no https://portals.aliexpress.com, para ver as vendas do Theo separadas |
| `SHOPEE_APP_ID` / `SHOPEE_APP_SECRET` | os mesmos da Bia (https://affiliate.shopee.com.br/open_api) |
| `IG_TOKEN` | o token do passo 2 |
| `GH_PAT` | token novo em https://github.com/settings/personal-access-tokens/new → acesso só ao repositório tech-tips-theo → permissão **Secrets: Read and write**. Serve para renovar o token do Instagram sozinho toda semana |

Opcionais: `IG_USER_ID`; `YT_CLIENT_ID`, `YT_CLIENT_SECRET`, `YT_REFRESH_TOKEN` (canal do YouTube do Theo); `TT_CLIENT_KEY`, `TT_CLIENT_SECRET`, `TT_REFRESH_TOKEN` (TikTok). Sem eles, essas redes são só puladas.

### 6. Primeiro teste
https://github.com/Biacolorim/tech-tips-theo/actions/workflows/videos-diarios.yml → **Run workflow** → quantidade 1 → desmarque "Publicar" para só gerar o vídeo. Baixe em "Artifacts" no fim da execução e confira. Estando bom, rode de novo marcando "Publicar".
Depois rode uma vez https://github.com/Biacolorim/tech-tips-theo/actions/workflows/renovar-token-instagram.yml para confirmar que a renovação do token funciona.

## Ajustes sem mexer no código
Em https://github.com/Biacolorim/tech-tips-theo/settings/variables/actions (**New repository variable**):

| Variável | Padrão | Para quê |
|---|---|---|
| `QTD_VIDEOS` | 1 | vídeos por execução |
| `PRECO_MIN` / `PRECO_MAX` | 15 / 250 | faixa de preço em R$ |
| `PRIORIDADE` | vendas | `vendas`, `equilibrio` ou `comissao` |
| `FONTES` | aliexpress,shopee | lojas usadas |
| `SHOPEE_PALAVRAS` | lista tech do main.py | buscas na Shopee, separadas por vírgula |
| `CATEGORIAS` | 44,7,509 | categorias do AliExpress |
| `NICHO_EXTRA` | — | termos extras aceitos como tecnologia |
| `BLOQUEIO` | — | termos extras a bloquear |

Fotos do Theo: pasta `persona/` (`gancho_*` abrem o vídeo, `cta_*` fecham, `theo_*` aparecem na dica).
Teste local sem API: `python main.py --demo`.

Transparência: o Theo nunca diz que comprou ou testou o produto; as dicas são gerais da categoria; toda legenda leva #publi, aviso de link de afiliado e de personagem de IA, e o Reels sai com o rótulo de IA do Instagram.

# Introdução

Um dos arquivos mais importantes para guardas personalizados, ele permite definir diversas propriedades customizáveis ​​e variadas linhas de diálogo para os guardas!

Observe que você pode adicionar ou remover qualquer propriedade conforme desejar, todas elas possuem valores padrão caso não sejam incluídas.

### *"Como posso remover alguma propriedade?"*

Cada bloco no editor tem um botão de alternância *(Ligado e Desligado)* na parte superior direito do bloco, caso você tenha deixado desligado ao salvar o programa não ira incluir aquele valor no `.json` e caso esteja ligado quando salvar o programa vai incluir aquele valor. *(Caso desligado o editor não ira permitir modificações naquele bloco até ativado novamente)*
___
# Geral
- `player_height`: Determina a altura do guarda durante sequências de salvamento. Tem um valor mínimo de 24 e um máximo de 80. *(Padrão: 48)*
- `player_sneak_height`: O mesmo, só que para quando o guarda está se esgueirando. Tem um mínimo de 8 e um máximo de 24. *(Padrão: 16)*
- `bb_quiz_answer`: Resposta para o quiz do Balloon Boy, quando ele faz a pergunta: "Qual é o motivo de você trabalhar aqui?". *(Padrão: "I was modded in")*
___
# Audio
- `theme_intro`: Permite personalizar o tema musical que é reproduzido durante a introdução do seu guarda na tela de título. 
A string deve ser uma referência a um arquivo de áudio `.ogg` localizado na pasta "**songs**", e o número deve representar o volume da música (0 = 0% de volume, 0.5 = 50% de volume, 1 = 100% de volume).
- `theme_game_over`: O mesmo que o anterior, mas referente ao tema que toca ao morrer para um animatrônico.
- `theme_victory`: O mesmo que o anterior, mas quando completou uma noite. Lembre-se de que isso substitui a faixa "6:00 AM", e **NÃO** o som do despertador.
- `theme_victory_night5`: O mesmo que o anterior, mas quando completou a quinta noite. Assim como no caso anterior, isso substitui a faixa "6:00 AM (Night 5)", mas não os sinos.
- `theme_victory_night6` O mesmo que o anterior, mas quando completou a sexta noite.
___
# Reprodutor de música
- `music_player`: Permite adicionar qualquer faixa da pasta "**songs**" ao **Music Player**. 
    - nome.
    - nome do arquivo.
    - andamento em batidas por minuto (BPM).
    - nome original.
    - fonte original. 
    - Além disso, um sexto valor pode ser passado se você desejar que sua música possa fazer loop. Deve conter os pontos inicial e final do seu loop.
___
# Diálogos
- `maze_rules_poster`: Diálogo para o guarda após ler o cartaz com as regras na **Freddy Fazbear's Pizza**.
- `maze_newspaper_1`: O mesmo, após ler o recorte de jornal na **Freddy Fazbear's Pizza**.
- `maze_newspaper_2`: O mesmo, após ler o recorte de jornal na **The New & Improved Freddy Fazbear's Pizza**.
- `maze_newspaper_3`: O mesmo, após ler o recorte de jornal em **Fazbear's Frights**.
- `upgrade_cadet_story`: Diálogo para o momento que o jogador interrompe **Upgrade Cadet** enquanto ele conta a história de "João e o Pé de Feijão".
- `withered_bonnie`: Insulto para quando **Withered Bonnie** estiver falando com o guarda em espanhol.
- `helpy`: Diálogo para o momento em que **Helpy** se oferece como um "amigo urso" e o guarda tenta corrigi-lo, dizendo que já tem um.
- `psy_friend_fredbear_house`: Diálogo para o momento da chegada ao local de recuperação em **William's Woods**, no qual o guarda questiona a necessidade de realizar operações de recuperação ali.
- `dreadbear`: Diálogo para o momento em que **Dreadbear** se dirige ao guarda, falando "**VOCÊ! GUARDA NOTURNO!**", antes de pedir um lanche saboroso.
___
# Spoilers
- `new_cassidy_dialogue`: Se o valor for verdadeiro *(true)*, o jogo buscará o arquivo `cutscene_Cassidy.txt` na pasta "**dialogue**" e o utilizará para o diálogo no momento em que o guarda começar a falar com **Cassidy** no final "Ultimate".  Se for falso *(false)*, o jogo utilizará o arquivo `ending_dialogue.txt`. Você pode usar essa propriedade caso queira que o guarda tenha mais opções de diálogo em comparação ao sistema antigo, ou se desejar que **Cassidy** converse com o guarda. *(Padrão: false, Recomendado: true)*
- `molten_freddy`: Diálogo para o momento após **Molten Freddy** se revelar de dentro da caixa trancada.
- `circus_baby` Diálogo referente à reação do guarda ao ouvir **Circus Baby** afirmar, de maneira descontraída e falsa, que eles iriam recuperá-la.
- `animdude`: Diálogo para a conversa constrangedora entre o guarda e **Animdude**.
- `popgoes`: "Se eu fizesse isso, você se tornaria o meuPOPGOES?"
- `rodney`: Diálogo sobre a descrença do guarda em relação à suposta fama de **Rodney**.
___
# Habilidade personalizada
- `ability`: A habilidade especial do seu guarda em **Four Layers Down** e na **Custom Night**.
___
# Parâmetros Four Layers Down
- `fld_parameters`: Parâmetros especiais para habilidades personalizadas.
    ### Seleção inicial
    - `animatronics`: Sua lista inicial de animatrônicos. O padrão é `16` *(Marionette)*. Cada animatrônico adicional incluído reduzirá a cota da rodada 1 em 1 unidade; portanto, não se esqueça de ajustar o parâmetro `starting_quota_increase` caso deseje forçar o jogador a lidar com um número maior de animatrônicos.
    - `unkillable_animatronics`: Torna esses animatrônicos impossíveis de serem removidos por qualquer meio *(Browboy, Ultra Deathcoin, Ultra Hook, Deathcoin, Mini-Reaper, Ultra Bomb, Prize King)*.
    - `upgrades`: As melhorias com as quais você começa. Elas permanecerão no seu inventário, mesmo que você mude para outro guarda. Tenha cuidado ao conceder ao jogador várias melhorias da mesma árvore de aprimoramentos *(por exemplo, ter tanto "Overcharge" quanto "Overcharge+")*; isso pode causar problemas inesperados!
    - `minigames`: Os minigames com os quais você começa. Deixar este valor vazio significa que você não começará com nenhum minigame. O padrão é `1 , 2 , 8`.
    - `consumables`: Os itens consumíveis com os quais você começa. Eles permanecerão no seu inventário, mesmo que você mude para outro guarda.
    ### Modificadores de seleção
    - `boosted_animatronics`: Animatrônicos que terão uma taxa de aparição aumentada durante a seleção, permitindo, na prática, que você defina um conjunto personalizado de Bobbiedots para o seu guarda.
    - `boosted_shops`: Lojas que, sempre que possível, aparecerão garantidamente entre as rodadas.
    - `disabled_shops`: Lojas que se tornarão inacessíveis por meio do menu de seleção e do menu **Ultra Doorway**.
    ### Desafios & Regimes
    - `perma_challenge`: Aplica um desafio da **Eleanor** permanente. Isso pode ser acumulado com outros desafios da **Eleanor** obtidos durante o jogo.
    - `natural_regimen`: Proporciona o efeito de qualquer regime Bobbiedot e pode ser acumulado com habilidades e regimes obtidos no decorrer do jogo.
    ### Economia
    - `extra_money`: A quantia de dinheiro adicional, além dos $30 (ou $50 no party mode) com os quais você começa. Pode ser um valor negativo.
    - `starting_tokens`: A quantidade de tokens com a qual você começa a cada noite. Pode ser um valor negativo
    - `minigame_token_multiplier`: Um multiplicador aplicado aos ganhos de tokens provenientes de minigames.
    - `blocked_token_multiplier`: Um multiplicador aplicado aos ganhos em tokens provenientes de bloquear animatrônicos.
    - `minigame_power_gain`: A quantidade de energia obtida para cada token conquistada em minigames. O valor padrão é 0 para a maioria dos guardas, exceto para **Sally**, cujo valor padrão é 0,25.
    - `power_bonus_multiplier`: Um multiplicador aplicado ao bônus de fim da noite referente à energia excedente.
    - `token_bonus_multiplier`: Um multiplicador aplicado ao bônus de fim da noite referente a tokens restantes.
    - `salvage_bonus_multiplier`: Um multiplicador aplicado aos valores de animatrônicos obtidos durante a seleção ou na loja **FazEnt Representative's**.
    - `shop_discount`: Um multiplicador aplicado aos preços das lojas.
    ### Energia & Dificuldade
    - `starting_power`: A quantidade de energia com a qual você começa a cada noite.
    - `power_rate`: A taxa com que sua energia diminui durante a noite.
    - `temperature_rate`: A taxa com que sua temperatura aumenta durante a noite.
    - `aggro_multiplier`: Um multiplicador aplicado aos níveis de IA dos animatrônicos. Não é possível definir os níveis de IA dos personagens ativos abaixo de 1 nem acima de 20.
    ### Progressão
    - `starting_quota_increase`: O valor a ser adicionado à sua cota inicial. Determina a quantidade de animatrônicos que você precisa selecionar na Rodada 1. Pode ser um valor negativo.
    - `nightly_quota_increase`: O valor a ser adicionado à sua cota noturna. Define a quantidade de animatrônicos que você precisa selecionar em cada rodada, a partir da Rodada 2. Pode ser um valor negativo.
    - `point_goal_base`: Utilizado apenas para as habilidades 8 ***(The Boss)*** e 19 ***(Sally)***; determina sua cota base de pontos. Pode ser um valor negativo.
    - `point_goal_nightly`: Utilizado apenas para as habilidades 8 ***(The Boss)*** e 19 ***(Sally)***; determina o quanto a sua cota de pontos aumenta a cada rodada. Pode ser um valor negativo.
    - `randomize_minigames`: Define se o seu conjunto de minigames é fixo ou aleatório *(como no caso da **Sally**)* a cada rodada. Se definido como falso, todos os minijogos serão fixos, mesmo ao utilizar a habilidade da **Sally**.
    ### Regras de compra
    - `upgrades_purchasable`: Se definido como falso, as melhorias não poderão mais ser adquiridas, e a loja do **Rockstar Freddy** será desativada.
    - `cartridges_purchasable`: Se definido como falso, os cartuchos de minigames não poderão mais ser obtidos, e as lojas de **Rockstar Bonnie** e **Carnie** serão desativadas. Além disso, impede que a melhoria "**Flashcart**" apareça.
    - `consumables_purchasable`: Se definido como falso, os itens consumíveis não poderão mais ser obtidos, e a loja da **Rockstar Chica** será desativada.
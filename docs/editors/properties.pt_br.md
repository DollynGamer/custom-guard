# Introdução

Um dos arquivos mais importantes para guardas personalizados! Ele permite definir diversas propriedades personalizáveis, além de várias linhas de diálogo para os guardas.

Observe que você pode adicionar ou remover qualquer propriedade conforme desejar. Todas elas possuem valores padrão caso não sejam incluídas.

### *"Como posso remover alguma propriedade?"*

Cada bloco no editor possui um botão de alternância *(Ligado e Desligado)* no canto superior direito. Caso você deixe o bloco desligado ao salvar, o programa não incluirá aquele valor no `.json`. Caso esteja ligado, o programa incluirá aquele valor ao salvar.

*(Enquanto estiver desligado, o editor não permitirá modificações naquele bloco até que ele seja ativado novamente.)*

___
# Geral

- `player_height`: Determina a altura do guarda durante as sequências de recuperação. Possui um valor mínimo de 24 e um máximo de 80. *(Padrão: 48)*
- `player_sneak_height`: O mesmo que o anterior, mas para quando o guarda está se esgueirando. Possui um valor mínimo de 8 e um máximo de 24. *(Padrão: 16)*
- `bb_quiz_answer`: Define a resposta para o quiz do Balloon Boy, quando ele faz a pergunta: "Qual é o motivo de você trabalhar aqui?". *(Padrão: "I was modded in")*

___
# Áudio

**OBSERVAÇÃO:** Diferente do controle deslizante do [editor de áudio](../editors/audio.md), o ajuste de som **afeta o volume no jogo normal!**

- `theme_intro`: Permite personalizar o tema musical reproduzido durante a introdução do seu guarda na tela de título.

  A string deve ser uma referência a um arquivo de áudio `.ogg` localizado na pasta "**songs**", e o número deve representar o volume da música *(0 = 0% de volume, 0.5 = 50% de volume, 1 = 100% de volume)*.

  Como você provavelmente não vai modificar esses valores manualmente, basta usar o controle deslizante para ajustar o volume *(recomendação: deixe sempre em 100%)*.
- `theme_game_over`: O mesmo que o anterior, mas referente ao tema que toca quando você morre para um animatrônico.
- `theme_victory`: O mesmo que o anterior, mas referente ao tema que toca ao completar uma noite. Lembre-se de que isso substitui a faixa "6:00 AM", e **NÃO** o som do despertador.
- `theme_victory_night5`: O mesmo que o anterior, mas referente ao tema que toca ao completar a quinta noite. Assim como no caso anterior, isso substitui a faixa "6:00 AM (Night 5)", mas não os sinos.
- `theme_victory_night6`: O mesmo que o anterior, mas referente ao tema que toca ao completar a sexta noite.

___
# Reprodutor de música

- `music_player`: Permite adicionar qualquer faixa da pasta "**songs**" ao **Music Player**.

  Cada faixa pode incluir os seguintes valores:
  - Nome de exibição.
  - Nome do arquivo.
  - Andamento em batidas por minuto (BPM).
  - Nome original.
  - Fonte original.

  Além disso, um sexto valor pode ser incluído caso você queira que sua música faça loop. Ele deve conter os pontos inicial e final do loop.

___
# Diálogos

- `maze_rules_poster`: Diálogo do guarda após ler o cartaz com as regras na **Freddy Fazbear's Pizza**.
- `maze_newspaper_1`: Diálogo do guarda após ler o recorte de jornal na **Freddy Fazbear's Pizza**.
- `maze_newspaper_2`: O mesmo que o anterior, mas após ler o recorte de jornal na **The New & Improved Freddy Fazbear's Pizza**.
- `maze_newspaper_3`: O mesmo que o anterior, mas após ler o recorte de jornal em **Fazbear's Frights**.
- `upgrade_cadet_story`: Diálogo para o momento em que o jogador interrompe **Upgrade Cadet** enquanto ele conta a história de "João e o Pé de Feijão".
- `withered_bonnie`: Insulto para quando **Withered Bonnie** estiver falando com o guarda em espanhol. *(Padrão: "gordo")*
- `helpy`: Diálogo para o momento em que **Helpy** se oferece como um "amigo urso" e o guarda tenta corrigi-lo, dizendo que já tem um.
- `psy_friend_fredbear_house`: Diálogo para o momento em que o guarda chega ao local de recuperação em **William's Woods** e questiona a necessidade de realizar operações de recuperação ali.
- `dreadbear`: Diálogo para o momento em que **Dreadbear** se dirige ao guarda, dizendo "**VOCÊ! GUARDA NOTURNO!**", antes de pedir um lanche saboroso.

___
# Spoilers

- `new_cassidy_dialogue`: Se o valor for verdadeiro *(true)*, o jogo buscará o arquivo `cutscene_Cassidy.txt` na pasta "**dialogue**" e o utilizará para o diálogo que ocorre quando o guarda começa a falar com **Cassidy** no final "Ultimate".

  Se o valor for falso *(false)*, o jogo utilizará o arquivo `ending_dialogue.txt`.

  Você pode utilizar essa propriedade caso queira que o guarda tenha mais opções de diálogo em comparação ao sistema antigo, ou caso queira que **Cassidy** converse com o guarda. *(Padrão: false, Recomendado: true)*
- `molten_freddy`: Diálogo para o momento após **Molten Freddy** se revelar de dentro da caixa trancada.
- `circus_baby`: Diálogo referente à reação do guarda ao ouvir **Circus Baby** afirmar, de maneira descontraída e falsa, que eles iriam recuperá-la.
- `animdude`: Diálogo para a conversa constrangedora entre o guarda e **Animdude**.
- `popgoes`: "Se eu fizesse isso, você se tornaria o meu POPGOES?"
- `rodney`: Diálogo sobre a descrença do guarda em relação à suposta fama de **Rodney**.

___
# Habilidade personalizada

- `ability`: Define a habilidade especial do seu guarda em **Four Layers Down** e na **Custom Night**.

___
# Parâmetros Four Layers Down

- `fld_parameters`: Define parâmetros especiais para habilidades personalizadas.

  ### Starting Selection

  - `animatronics`: Sua lista inicial de animatrônicos. O padrão é `16` *(Marionette)*. Cada animatrônico adicional incluído reduzirá a cota da Rodada 1 em 1 unidade. Portanto, não se esqueça de ajustar o parâmetro `starting_quota_increase` caso queira forçar o jogador a lidar com um número maior de animatrônicos.
  - `unkillable_animatronics`: Torna esses animatrônicos impossíveis de serem removidos por qualquer meio *(Browboy, Ultra Deathcoin, Ultra Hook, Deathcoin, Mini-Reaper, Ultra Bomb, Prize King)*.
  - `upgrades`: Define as melhorias com as quais você começa. Elas permanecerão no seu inventário, mesmo que você mude para outro guarda. Tenha cuidado ao conceder ao jogador várias melhorias da mesma árvore de aprimoramentos *(por exemplo, ter tanto "Overcharge" quanto "Overcharge+")*, pois isso pode causar problemas inesperados!
  - `minigames`: Define os minigames com os quais você começa. Deixar esse valor vazio significa que você não começará com nenhum minigame. O padrão é `1, 2, 8`.
  - `consumables`: Define os itens consumíveis com os quais você começa. Eles permanecerão no seu inventário, mesmo que você mude para outro guarda.

  ### Selection Modifiers

  - `boosted_animatronics`: Animatrônicos que terão uma taxa de aparição aumentada durante a seleção, permitindo, na prática, que você defina um conjunto personalizado de Bobbiedots para o seu guarda.
  - `boosted_shops`: Lojas que, sempre que possível, aparecerão garantidamente entre as rodadas.
  - `disabled_shops`: Lojas que se tornarão inacessíveis por meio do menu de seleção e do menu **Ultra Doorway**.

  ### Challenges & Regimens

  - `perma_challenge`: Aplica um desafio permanente da **Eleanor**. Esse desafio pode ser acumulado com outros desafios da **Eleanor** obtidos durante o jogo.
  - `natural_regimen`: Proporciona o efeito de qualquer regime Bobbiedot. Esse efeito pode ser acumulado com habilidades e regimes obtidos no decorrer do jogo.

  ### Economy

  - `extra_money`: Define a quantia de dinheiro adicional, além dos $30 (ou $50 no Party Mode) com os quais você começa. Pode ser um valor negativo.
  - `starting_tokens`: Define a quantidade de tokens com a qual você começa a cada noite. Pode ser um valor negativo.
  - `minigame_token_multiplier`: Multiplicador aplicado aos ganhos de tokens provenientes de minigames.
  - `blocked_token_multiplier`: Multiplicador aplicado aos ganhos de tokens provenientes de bloqueios de animatrônicos.
  - `minigame_power_gain`: Define a quantidade de energia obtida para cada token conquistado em minigames. O valor padrão é 0 para a maioria dos guardas, exceto para **Sally**, cujo valor padrão é 0,25.
  - `power_bonus_multiplier`: Multiplicador aplicado ao bônus de fim de noite referente à energia excedente.
  - `token_bonus_multiplier`: Multiplicador aplicado ao bônus de fim de noite referente aos tokens restantes.
  - `salvage_bonus_multiplier`: Multiplicador aplicado aos valores de animatrônicos obtidos durante a seleção ou na loja **FazEnt Representative's**.
  - `shop_discount`: Multiplicador aplicado aos preços das lojas.

  ### Power & Difficulty

  - `starting_power`: Define a quantidade de energia com a qual você começa a cada noite.
  - `power_rate`: Define a taxa com que sua energia diminui durante a noite.
  - `temperature_rate`: Define a taxa com que sua temperatura aumenta durante a noite.
  - `aggro_multiplier`: Multiplicador aplicado aos níveis de IA dos animatrônicos. Não é possível definir os níveis de IA dos personagens ativos abaixo de 1 nem acima de 20.

  ### Progression

  - `starting_quota_increase`: Valor adicionado à sua cota inicial. Determina a quantidade de animatrônicos que você precisa selecionar na Rodada 1. Pode ser um valor negativo.
  - `nightly_quota_increase`: Valor adicionado à sua cota noturna. Determina a quantidade de animatrônicos que você precisa selecionar em cada rodada, a partir da Rodada 2. Pode ser um valor negativo.
  - `point_goal_base`: Utilizado apenas para as habilidades 8 ***(The Boss)*** e 19 ***(Sally)***. Determina sua cota base de pontos. Pode ser um valor negativo.
  - `point_goal_nightly`: Utilizado apenas para as habilidades 8 ***(The Boss)*** e 19 ***(Sally)***. Determina quanto sua cota de pontos aumenta a cada rodada. Pode ser um valor negativo.
  - `randomize_minigames`: Define se o conjunto de minigames será fixo ou aleatório *(como no caso da **Sally**)* a cada rodada. Se definido como falso, todos os minigames serão fixos, mesmo ao utilizar a habilidade da **Sally**.

  ### Purchasing Rules

  - `upgrades_purchasable`: Se definido como falso, as melhorias não poderão mais ser adquiridas, e a loja do **Rockstar Freddy** será desativada.
  - `cartridges_purchasable`: Se definido como falso, os cartuchos de minigames não poderão mais ser obtidos, e as lojas do **Rockstar Bonnie** e **Carnie** serão desativadas. Além disso, impede que a melhoria "**Flashcart**" apareça.
  - `consumables_purchasable`: Se definido como falso, os itens consumíveis não poderão mais ser obtidos, e a loja do **Rockstar Chica** será desativada.
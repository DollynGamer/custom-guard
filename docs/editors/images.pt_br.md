# Introdução

Esse é um editor bem simples. Tudo que você precisa saber já está informado nos próprios menus, mas vou deixar alguns detalhes extras nessa documentação, caso necessário.

Como existem 3 categorias, vou separá-las para facilitar.

___
# Imagens do guarda

- `icon.png` *Ícone do guarda*: Uma imagem de 48x48 que serve como ícone geral do guarda. Normalmente, trata-se de uma imagem do rosto dele, visto de frente.
- `portrait.png` *Retrato do guarda*: O retrato do guarda na Galeria de Extras. Pode ter a resolução que você quiser! Pense nele como a imagem principal *(key art)* do guarda.
- `outside.png` *Retrato do lado de fora*: Uma imagem de 640x256 que aparece durante a cena de abertura. Deve retratar o guarda olhando para cima, em direção à pizzaria.
- `silhouette.png` *Silhueta*: Uma imagem de 96x128 que retrata a silhueta do guarda, de pé em frente à pizzaria após sair do táxi.
- `reflection.png` *Reflexo no monitor*: Uma imagem de 1280x360 que mostra o guarda olhando para o monitor enquanto o abre. A imagem deve ser dividida em duas metades: a da esquerda mostra o guarda em uma situação normal, enquanto a da direita o mostra em uma situação de perigo.
- `minigame.png` *Sprites de minigame*: Uma imagem de 64x16 que retrata quatro quadros do guarda, conforme aparecem nos intervalos que antecedem as sequências de recuperação.

  Certifique-se de usar apenas as quatro cores presentes no exemplo; caso contrário, elas não serão recoloridas corretamente ao alternar entre os diferentes locais.
- `selection.png` *Seleção*: Uma imagem de 960x360 do seu guarda, exibido de frente, geralmente olhando na direção do jogador, e dividida em duas metades: a metade esquerda mostra o guarda em cores plenas, enquanto a metade direita apresenta o mesmo design totalmente escurecido, com apenas os olhos visíveis.
- `mask.png` *Parte interna da máscara*: Uma imagem de 1280x480 que retrata o interior da máscara usada pelo seu guarda. Assim como o arquivo `reflection.png`, ela deve ser dividida em duas metades: a metade da esquerda corresponde à máscara padrão do seu guarda, enquanto a da direita refere-se à versão exibida quando o aprimoramento "Óculos Legais" *(Cool Glasses)* está ativo. Os 60 pixels superiores e inferiores são ocultados quando a máscara está sendo usada; a parte inferior só se torna visível no momento em que o guarda coloca a máscara.

___
# Telas finais

Todas as imagens devem ter 640x360.

Existe uma opção de prévia; se você tiver a pasta **Image Bases (NOT USED INGAME)**, poderá visualizar suas imagens personalizadas com os respectivos planos de fundo.

- `evil.png` *Final Mal*: Deve aparecer em um canto como uma das vítimas do incêndio, com seu nome mencionado nos obituários. Use a fonte **Times New Roman** ou encontre uma maneira criativa de ocultar o local onde o nome deveria estar!
- `good.png` *Final Bom*: A imagem deve mostrá-lo olhando para o nascer do sol e, mais especificamente, para os balões que se afastam flutuando.
- `money.png` *Final Dinheiro*: Deve retratá-lo sentado de forma desconfortável à mesa de jantar, com a mão do chefe sobre o ombro ou as costas dele.
- `slacker.png` *Final Preguiçoso*: Deve retratá-lo relaxando em casa, com o brilho suave da televisão iluminando enquanto passa seu tempo livre.

Claro, sinta-se à vontade para quebrar essas convenções como bem entender! Elas representam apenas o que *geralmente* acontece. Sinta-se livre para ousar, se quiser!

___
# Cutscenes

Como mencionado anteriormente, existe uma opção de prévia para algumas imagens.

*(Versão 2.1.4 ou superior)* Agora você pode incluir `talksprites` personalizados do **Michael** e da **Vanny** nas cutscenes do estacionamento envolvendo guardas personalizados!

- Cutscenes
    - `conversation.png` *Conversa*: Uma imagem de 800x232 do seu guarda, visto de lado e olhando para baixo à direita. A imagem é dividida em duas metades: a metade esquerda mostra o guarda em pé, observando **Cassidy**, enquanto a metade direita mostra o guarda agachado, aproximando-se de **Cassidy** e falando, geralmente com a boca aberta.
    - `endphoto.png` *Foto final*: Uma imagem de 280x360 que retrata uma foto polaroid do seu guarda após os eventos da rota "Ultimate". Onde será que ele está agora? Você decide!
    - `files.png` *Arquivos*: Uma imagem de 480x232 do guarda, em um ângulo de baixo para cima, olhando para os arquivos do Talbert.
    - `gameover.png` *Game Over*: Uma imagem de 240x232, consistindo em um desenho em tons de cinza do cadáver do guarda, com seu rosto ensanguentado coberto por uma caveira em estilo cartoon.
    - `heldfiles.png` *Arquivos retidos*: Uma imagem de 585x232, composta por um loop de três quadros, que mostra o guarda segurando os arquivos de Talbert. Pode ser removida caso a mão do seu guarda seja visualmente semelhante a uma mão comum.
    - `springtrap.png` *Springtrap*: Uma imagem de 480x232 do guarda, em um enquadramento simétrico, de frente e em ângulo de baixo para cima. O espaço acima dele deve permanecer livre e, caso o contorno da figura seja branco, parte dele deve ser recortada para permitir uma melhor integração.
- Extra
    - `extramichael_.png`: Com dimensões de 640x256, estes são `talksprites` adicionais para o Michael, destinados a cenas de diálogo personalizadas. Embora haja apenas um aqui, você pode adicionar quantos quiser, basta numerá-los corretamente (02, 03, 04, etc.). Você pode fazer com que eles apareçam no jogo usando a [função](../editors/dialogues_functions.md) `setActor` e definindo o valor numérico para algo superior à quantidade de sprites presentes no jogo original. Os sprites personalizados do Michael começam a partir do 7; portanto, se você quiser que o `extramichael_01` apareça no jogo, utilize o comando `"setActor", 7` *(8, 9, 10, 11, etc.)*.
    - `extravanny_.png`: O mesmo vale para a Vanny. Os sprites personalizados dela começam no índice 9; portanto, para fazer com que `extravanny_01` apareça no jogo, digite `"setActor", 9` *(10, 11, 12, 13, etc.)*.
    - Esses sprites de diálogo não precisam ser, necessariamente, da Vanny ou do Michael. Você pode usar esse recurso para incluir personagens extras em cenas de diálogo que, de outra forma, não apareceriam!
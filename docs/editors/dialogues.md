# Introdução

O Editor de Dialogos é bem complexo comparado a outros Editores, ja que existe varios dialogos e comandos no **Frickbears** e que não é tão amigavel para novatos, então recomendamos seguir a mesma linha dos dialogos do template, e se quiser, experimente um pouco com os comandos!
___
# Categorias

Existem 5 categorias: **Opening**, **Bar Conversations**, **Cutscenes**, **Endings** e **Boatride**. Cada um com um ou mais arquivos `.txt` inclusos em cada categorias
___
# Preview

Botão de **Next** e **Previous** para avançar e retornar um dialogo na preview, a preview obdece comandos de forma similar ao jogo original, o que deve ajudar você bastante a ver visualmente como cada comando funciona sem precisar abrir e varias vezes **Frickbears**.

Acima da posição de **Dialogue** aparece caso você esteja vendo um dialogo dentro de um **Split**, **Equal Branch** e **Different Branch**
___
# Comandos

Você pode colocar **Comandos** apenas em dialogos da categoria **Cutscenes**, caso seu objetivo é entender de forma mais detalhada os comandos [clique aqui](../editors/dialogues_commands.md).
___
# Legacy

Dialogos do tipo **Legacy** não aceitam nomes dos personagens, muito menos comandos.
___
# Bar Conversations

Dialogos que aparecem no bar em **Four Layers Down**.

Você pode adicionar novos personagens em **Bar Conversations** tanto para `give.txt` e `receive.txt` usando o botão "+" ao lado da lista de nomes em **Conversations**.

Novos personagens servem tanto para você colocar conversas entre seu guarda com personagens **originais de Frickbears**, tanto com personagens de outros mods *(como incluso no template: **Luigi (Basic Guard Template)**)*.

Sempre que você for utilizar algum personagem de mods coloque o nome da **PASTA** do guarda, **Frickbears** utiliza o nome da pasta como o nome interno de seu guarda. E sim, você **deve** incluir os parenteses caso esteja no nome da pasta, **Frickbears** automaticamente discarta qualquer texto incluso nos parenteses, isso visa permitir a compatibilidade com múltiplos guardas personalizados que possuam o mesmo primeiro nome.

| Original        | No Jogo           |
| :-------------: | :-------------: |
| Luigi (Basic Guard Template) | Luigi |

Você deve ter percebido que `receive.txt` é o unico que inclui um **"Generic"** e isso é para o **SEU** guarda ter um dialogo com qualquer outro personagem que você não tenha definido *(basicamente um dialogo padrão)*.
___
# Cutscenes

Você deve ter notado que existem muitos dialogos nessa categoria, isso é porque existe um dialogo para cada final do **Frickbears** então provavelmente é nessa area que você vai passar mais tempo editando.

Recomendamos você manter grande parte desses dialogos como estão e apenas modificar o nome do seu personagem e seu dialogo, principalmente para `cutscene_Midnight_Failed.txt` ja que ele contem varias bifurcações e pode ser um pouco complexo, principalmente para novatos.

Caso seu objetivo é entender de forma mais detalhada os comandos [clique aqui](../editors/dialogues_commands.md).

Você pode reordenar os blocos dos dialogos usando drag-and-drop, segure o botão esquerdo do seu mouse nos 6 pontinhos ao lado do numero do dialogo.

Quando você estiver colocando o nome de algum personagem no dialogo, um icone do "Speaker" atualiza sempre, esse icone aceita nomes dos personagens originais de **Frickbears** do jeito que são utilizados no jogo *(por exemplo: Hooded Man)* e nome de guardas personalizados também *(que são apenas Grike e Luigi inicialmente, você pode incluir mais guardas personalizados dentro da pasta de **Ultra Custom Guard** que pode ser um pouco complicado, então só mexa nisso caso você sabe um pouco de `.json`)*
___
# Endings

Existem duas categorias: `ending_dialogue.txt` e `cutscene_Cassidy.txt`, pode ser um pouco confuso ter dois `.txt` para a mesma coisa mas o `ending_dialogue.txt` é um dialogo **legacy** que é mantido para compatibilidade, mas normalmente é usado por muitos guardas personalizados.

Para você usar a versão atualizada "`cutscene_Cassidy.txt`" você tem que ativar "**New Cassidy Dialogue**" em [Properties Editor](app://properties) na categoria **Spoiler**, é a primeira opção.

Ao lado de **Dialogue** em `ending_dialogue.txt` existe um botão **Photo Caption** que é o texto descritivo da fotografia do guarda nos créditos do final.
___
# Boatride

Nada de diferente, é só os dialogos da viagem de barco no final de **Four Layers Down**.
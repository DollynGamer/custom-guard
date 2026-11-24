# Introdução

O Editor de Diálogos é bem complexo quando comparado aos outros editores, já que existem vários diálogos e comandos no **Frickbear's**, e nem tudo é tão amigável para novatos. Por isso, recomendamos seguir a mesma linha dos diálogos do template. E, se quiser, experimente um pouco com os comandos!

___
# Categorias

Existem 5 categorias: **Opening**, **Bar Conversations**, **Cutscenes**, **Endings** e **Boatride**. Cada uma possui um ou mais arquivos `.txt`.

___
# Prévia

Os botões **Próximo** e **Anterior** permitem avançar ou retornar um diálogo na prévia. Ela obedece aos comandos de forma similar ao jogo original, o que deve ajudar bastante a visualizar como cada comando funciona sem precisar abrir e fechar o **Frickbear's** várias vezes.

Acima da posição de **Diálogo**, será exibido um aviso caso você esteja visualizando um diálogo dentro de um **Split**: **Ramificação igual** e **Ramificação diferente**.

___
# Comandos

Você pode colocar **Comandos** apenas em diálogos da categoria **Cutscenes**. Caso seu objetivo seja entender os comandos de forma mais detalhada, [clique aqui](../editors/dialogues_commands.md).

___
# Legado

Diálogos do tipo **Legado** não aceitam nomes de personagens, muito menos comandos.

___
# Bar Conversations

Diálogos que aparecem no bar em **Four Layers Down**.

Você pode adicionar novos personagens em **Bar Conversations**, tanto para `give.txt` quanto para `receive.txt`, usando o botão "+" ao lado da lista de nomes em **Conversas**.

Novos personagens servem tanto para você criar conversas entre seu guarda e personagens **originais de Frickbear's**, quanto com personagens de outros mods *(como o que já está incluso no template: **Luigi (Basic Guard Template)**)*.

Sempre que você for utilizar algum personagem de mod, coloque o nome da **PASTA** do guarda. **Frickbear's** utiliza o nome da pasta como nome interno do guarda. E sim, você **deve** incluir os parênteses caso eles estejam presentes no nome da pasta! **Frickbear's** automaticamente descarta qualquer texto incluso nos parênteses, o que permite a compatibilidade entre múltiplos guardas personalizados que possuam o mesmo primeiro nome.

| Original | No Jogo |
| :---: | :---: |
| Luigi (Basic Guard Template) | Luigi |

Você deve ter percebido que `receive.txt` é o único que inclui um **"GENERIC"**. Isso serve para que o **SEU** guarda tenha um diálogo com qualquer outro personagem que você não tenha definido *(basicamente, um diálogo padrão)*.

___
# Cutscenes

Você deve ter notado que existem muitos diálogos nessa categoria. Isso acontece porque existe um diálogo para cada final do **Frickbear's**, então provavelmente é nessa área que você vai passar mais tempo editando.

Recomendamos que você mantenha grande parte desses diálogos como estão e apenas modifique o nome do seu personagem e suas falas, principalmente em `cutscene_Midnight_Failed.txt`, já que ele contém várias bifurcações e pode ser um pouco complexo, especialmente para novatos.

Caso seu objetivo seja entender os comandos de forma mais detalhada, [clique aqui](../editors/dialogues_commands.md).

Você pode reordenar os blocos dos diálogos usando arrastar e soltar. Segure o botão esquerdo do mouse nos 6 pontinhos ao lado do número do diálogo.

Quando você estiver colocando o nome de algum personagem no diálogo, o ícone do "Interlocutor" atualiza automaticamente. Esse ícone aceita [nomes dos personagens originais de **Frickbear's**](../editors/dialogues_characters.md) da forma como são utilizados no jogo *(por exemplo: Hooded Man)* e também nomes de guardas personalizados *(que inicialmente são apenas Grike e Luigi. Você pode incluir mais guardas personalizados dentro da pasta do **Ultra Custom Guard**, mas isso pode ser um pouco complicado. Então, só mexa nisso caso saiba um pouco de `.json`)*.

Você também pode usar "**Self**" como nome. **Ultra Custom Guard** vai automaticamente entender esse valor como o **nome da sua pasta** *(apenas quando o arquivo é salvo; durante a edição, ainda mostrará como Self)*. Então, tome um pouco de cuidado com isso, sendo mais recomendado escrever o nome manualmente.

___
# Endings

Existem dois arquivos: `ending_dialogue.txt` e `cutscene_Cassidy.txt`. Pode ser um pouco confuso ter dois `.txt` para a mesma coisa, mas `ending_dialogue.txt` é um diálogo **Legado** que é mantido para compatibilidade, embora ainda seja utilizado por muitos guardas personalizados.

Para utilizar a versão atualizada, `cutscene_Cassidy.txt`, você precisa ativar "**New Cassidy Dialogue**" no [Editor de Propriedades](app://properties), na categoria **Spoiler**. É a primeira opção.

Ao lado de **Dialogue** em `ending_dialogue.txt`, existe um botão **Legenda da foto**, que corresponde ao texto descritivo da fotografia do guarda nos créditos do final.

___
# Boatride

Nada de diferente, são apenas os diálogos da viagem de barco no final de **Four Layers Down**.
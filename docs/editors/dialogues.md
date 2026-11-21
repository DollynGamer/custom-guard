# Introdução

O Editor de Dialogos é bem complexo comparado a outros Editores, ja que existe varios dialogos e comandos no **Frickbear's** e que não é tão amigavel para novatos, então recomendamos seguir a mesma linha dos dialogos do template, e se quiser, experimente um pouco com os comandos!
___
# Categorias

Existem 5 categorias: **Abertura**, **Conversas no bar**, **Cutscenes**, **Finais** e **Passeio de barco**. Cada um com um ou mais arquivos `.txt` inclusos em cada categorias
___
# Prévia

Botão de **Próximo** e **Anterior** para avançar e retornar um dialogo na prévia, a prévia obdece comandos de forma similar ao jogo original, o que deve ajudar você bastante a ver visualmente como cada comando funciona sem precisar abrir e varias vezes **Frickbear's**.

Acima da posição de **Dialogo** aparece caso você esteja vendo um dialogo dentro de um **Split**: **Equal Branch** e **Different Branch**
___
# Comandos

Você pode colocar **Comandos** apenas em dialogos da categoria **Cutscenes**, caso seu objetivo é entender de forma mais detalhada os comandos [clique aqui](../editors/dialogues_commands.md).
___
# Legacy

Dialogos do tipo **Legacy** não aceitam nomes dos personagens, muito menos comandos.
___
# Conversas no bar

Dialogos que aparecem no bar em **Four Layers Down**.

Você pode adicionar novos personagens em **Conversas no bar** tanto para `give.txt` e `receive.txt` usando o botão "+" ao lado da lista de nomes em **Conversas**.

Novos personagens servem tanto para você colocar conversas entre seu guarda com personagens **originais de Frickbear's**, tanto com personagens de outros mods *(como incluso no template: **Luigi (Basic Guard Template)**)*.

Sempre que você for utilizar algum personagem de mods coloque o nome da **PASTA** do guarda, **Frickbear's** utiliza o nome da pasta como o nome interno de seu guarda. E sim, você **deve** incluir os parenteses caso esteja no nome da pasta, **Frickbear's** automaticamente discarta qualquer texto incluso nos parenteses, isso visa permitir a compatibilidade com múltiplos guardas personalizados que possuam o mesmo primeiro nome.

| Original        | No Jogo           |
| :-------------: | :-------------: |
| Luigi (Basic Guard Template) | Luigi |

Você deve ter percebido que `receive.txt` é o unico que inclui um **"GENERIC"** e isso é para o **SEU** guarda ter um dialogo com qualquer outro personagem que você não tenha definido *(basicamente um dialogo padrão)*.
___
# Cutscenes

Você deve ter notado que existem muitos dialogos nessa categoria, isso é porque existe um dialogo para cada final do **Frickbear's** então provavelmente é nessa area que você vai passar mais tempo editando.

Recomendamos você manter grande parte desses dialogos como estão e apenas modificar o nome do seu personagem e seu dialogo, principalmente para `cutscene_Midnight_Failed.txt` ja que ele contem varias bifurcações e pode ser um pouco complexo, principalmente para novatos.

Caso seu objetivo é entender de forma mais detalhada os comandos [clique aqui](../editors/dialogues_commands.md).

Você pode reordenar os blocos dos dialogos usando arrastar e soltar, segure o botão esquerdo do seu mouse nos 6 pontinhos ao lado do numero do dialogo.

Quando você estiver colocando o nome de algum personagem no dialogo, um icone do "Orador" atualiza sempre, esse icone aceita [nomes dos personagens originais de **Frickbear's**](../editors/dialogues_characters.md) do jeito que são utilizados no jogo *(por exemplo: Hooded Man)* e nome de guardas personalizados também *(que são apenas Grike e Luigi inicialmente, você pode incluir mais guardas personalizados dentro da pasta de **Ultra Custom Guard** que pode ser um pouco complicado, então só mexa nisso caso você sabe um pouco de `.json`)*

Você também pode usar "**Self**" como nome, **Ultra Custom Guard** vai automaticamente entender esse valor como o **nome da sua pasta** *(apenas quando o arquivo é salvo, na edição ainda mostrara como Self)*, então tome um pouco de cuidado com isso, é mais recomendado escrever o nome manualmente.
___
# Finais

Existem duas categorias: `ending_dialogue.txt` e `cutscene_Cassidy.txt`, pode ser um pouco confuso ter dois `.txt` para a mesma coisa mas o `ending_dialogue.txt` é um dialogo **legacy** que é mantido para compatibilidade, mas normalmente é usado por muitos guardas personalizados.

Para você usar a versão atualizada "`cutscene_Cassidy.txt`" você tem que ativar "**New Cassidy Dialogue**" em [Editor de Propriedades](app://properties) na categoria **Spoiler**, é a primeira opção.

Ao lado de **Dialogue** em `ending_dialogue.txt` existe um botão **Legenda da foto** que é o texto descritivo da fotografia do guarda nos créditos do final.
___
# Passeio de barco

Nada de diferente, é só os dialogos da viagem de barco no final de **Four Layers Down**.
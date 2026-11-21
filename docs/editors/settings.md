# Introdução

Não é um editor, mas é um menu necessario, aqui é onde você pode exportar seu guarda para **Frickbear's** de forma simples e rapido.
___
# Informações do projeto
Informações sobre o Guard atualmente selecionado.

- `Nome do projeto`: Nome da sua pasta, não é recomendado mudar esse nome caso você ja tenha todos os dialogos implementados, ja que isso obrigaria você a trocar todos os dialogos novamente para o novo nome do projeto. Só é recomendado trocar caso seja para adicionar uma informação extra entre parenteses *(por exemplo, o nome do seu personagem é **Luigi** mas ja existe outro **Luigi**, então você pode colocar o nome do seu projeto como **Luigi (Não é o Luigi template)**, agora seu projeto não vai entrar em conflito com o outro guarda)*.

*(você tambem pode mudar o nome da pasta manualmente caso queira)*
___
# Backups do projeto
Gerencie os arquivos de backup criados durante a edição do seu Guard.

**Ultra Custom Guard** cria arquivos de backup caso você queira restaurar alguma informação anterior, todos ficam salvos na pasta raiz do seu projeto, caso você não queira mais usar **Ultra Custom Guard** e não quer mais esses arquivos de backup no seu projeto, clique no botão **Limpar Backups** e todos esses arquivos vão ser apagados. *(você também pode apagar a pasta **.ultraCG** caso realmente não queira mais usar o programa)*.

Caso sua duvida seja sobre os arquivos backups serem exportados junto com o projeto, fique tranquilo, **Ultra Custom Guard** automaticamente retira todos os backups *(incluindo a pasta **.ultraCG**)* do seu projeto.

**Cuidado ao limpar backups**, o programa limpa todos, então caso você queira apenas apagar backups de imagem, outros backups serão apagados junto.
___
# README Personalizado
Caso você queira incluir um `README.txt` para substituir uma documentação com alguma informação que você acha interessante.

Você pode personalizar com qualquer mensagem, o valor padrão é um tutorial de como importar seu guarda dentro de **Frickbear's**
___
# Exportar projeto
- `Exportar como pasta`: Exporta seu projeto em forma de pasta, basicamente uma cópia do que você tem atualmente só que limpo de pastas/backups do **Ultra Custom Guard**
- `Exportar como zip`: O mesmo, a diferença é que exporta em um formato `.zip`.

Ambos tem 3 opções extras: "Incluir README Personalizado", "Exportação limpa" e "Remover sprites "extras""
- `"Incluir README Personalizado"`: Vai incluir/substituir um README no seu projeto, caso você selecione a opção de "Exportação limpa" esse README ainda sera incluso.
- `"Exportação limpa"`: Retira documentação e imagens que são usados apenas para edição:
    - README.txt
    - README_ForParameters.txt
    - SPOILER_README.txt
    - Image Bases (NOT USED INGAME)
- `"Remover sprites "extras""`: Retira **TODOS** os arquivos com nome `extramichael_.png` e `extravanny_.png`, **NÃO** ative essa opção caso você tenha algum sprite extra personalizado.

Ao exportar, evite ter duas pastas/zips com o mesmo nome, normalmente **Ultra Custom Guard** se recusa a exportar caso exista um arquivo igual.
# Introdução

Não é um editor, mas é um menu necessário. Aqui é onde você pode exportar seu guarda para **Frickbear's** de forma simples e rápida.

___
# Informações do projeto

Informações sobre o guarda atualmente selecionado.

- `Nome do projeto`: Nome da sua pasta. Não é recomendado mudar esse nome caso você já tenha todos os diálogos implementados, pois isso obrigaria você a alterar todos os diálogos novamente para o novo nome do projeto.

  Só é recomendado mudar caso queira adicionar alguma informação extra entre parênteses *(por exemplo, o nome do seu personagem é **Luigi**, mas já existe outro **Luigi**. Nesse caso, você pode colocar o nome do seu projeto como **Luigi (Não é o Luigi template)**. Assim, seu projeto não entrará em conflito com o outro guarda)*.

*(Você também pode mudar o nome da pasta manualmente, caso queira.)*

___
# Backups do projeto

Gerencie os arquivos de backup criados durante a edição do seu guarda.

**Ultra Custom Guard** cria arquivos de backup caso você queira restaurar alguma informação anterior. Todos eles ficam salvos na pasta raiz do seu projeto.

Caso você não queira mais usar **Ultra Custom Guard** e também não queira manter esses arquivos de backup no seu projeto, clique no botão **Limpar Backups** para apagar todos eles. *(Você também pode apagar a pasta **.ultraCG** caso realmente não queira mais usar o programa.)*

Caso sua dúvida seja sobre os arquivos de backup serem exportados junto com o projeto, fique tranquilo! **Ultra Custom Guard** remove automaticamente todos os backups *(incluindo a pasta **.ultraCG**)* durante a exportação.

**Cuidado ao limpar backups!** O programa apaga todos eles. Portanto, caso você queira apagar apenas os backups de imagem, os outros backups também serão apagados.

___
# README Personalizado

Caso você queira incluir um `README.txt` para substituir a documentação original por alguma informação que considere interessante, você pode personalizá-lo aqui.

Você pode colocar qualquer mensagem. O conteúdo padrão é um tutorial de como importar seu guarda dentro de **Frickbear's**.

___
# Exportar projeto

- `Exportar como pasta`: Exporta seu projeto em forma de pasta, basicamente uma cópia do que você tem atualmente, mas sem as pastas e os backups do **Ultra Custom Guard**.
- `Exportar como zip`: A mesma coisa, mas exporta seu projeto em formato `.zip`.

Ambos possuem 3 opções extras: "Incluir README Personalizado", "Exportação limpa" e "Remover sprites extras".

- `"Incluir README Personalizado"`: Inclui ou substitui o README do seu projeto pelo README personalizado. Caso você selecione a opção "Exportação limpa", esse README ainda será incluído.
- `"Exportação limpa"`: Remove documentações e imagens que são utilizadas apenas durante a edição:
    - README.txt
    - README_ForParameters.txt
    - SPOILER_README.txt
    - Image Bases (NOT USED INGAME)
- `"Remover pasta de falas"`: Remove a pasta "**voicelines**" na sua exportação, util caso você queira manter os arquivos do template sem enviar para a versão final.
- `"Remover pasta de músicas"`: Remove a pasta "**songs**" na sua exportação, util caso você queira manter os arquivos do template sem enviar para a versão final.
- `"Remover sprites extras"`: Remove **TODOS** os arquivos com os nomes `extramichael_.png` e `extravanny_.png`. **NÃO** ative essa opção caso você tenha algum sprite extra personalizado.

Ao exportar, evite ter duas pastas ou arquivos `.zip` com o mesmo nome. Normalmente, **Ultra Custom Guard** se recusa a exportar caso já exista um arquivo com o mesmo nome.
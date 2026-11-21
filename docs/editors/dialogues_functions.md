# Introdução

Existem varias funções em **Frickbear's**, neste documento iremos mostrar cada um documentado pelo próprio desenvolvedor nos arquivos `README.txt`, `README_ForParameters.txt` e `SPOILER_README.txt`
___
# Audio
- `playSound`: Reproduz um efeito sonoro. 
    - `sound`: se refere a um recurso sonoro no jogo. 
    - `priority`: número que define a prioridade do canal para o som *(todas as instâncias disso são 10 no jogo, então você pode deixar por isso mesmo se não entender!)* 
    - `loop`: determina se o som irá repetir ou não. Normalmente definido como falso. 
    - `volume` número que determina o volume/ganho do som. *(0 = 0% do volume, 0.5 = 50% do volume e 1 = 100% do volume)*.
- `stopSound`: Interrompe um efeito sonoro que está tocando atualmente
    - `sound`: tem o mesmo significado mencionado acima.
- `playMusic`: Reproduz uma faixa musical.
    - `track`: se refere a um recurso sonoro dentro do jogo, geralmente, músicas possuem o prefixo "mus_". 
    - `volume`: tem o mesmo significado mencionado acima.
- `fadeMusic`: Altera gradualmente o volume de um som para um novo nível ao longo de um determinado período de tempo. Geralmente utilizado para faixas musicais, mas funciona com qualquer tipo de som! 
    - `sound`: se refere ao recurso sonoro *(asset)* cujo volume será alterado. 
    - `newVolume` número que define o novo nível de volume do som. Utiliza a mesma métrica mencionada anteriormente. 
    - `ms`: número que representa o tempo, **em milissegundos**, necessário para realizar essa alteração de volume. 1000ms = 1 segundo.
___
# Tela
- `fadeOut`: A tela escurece até ficar preta.
    - `seconds`: é um número que determina quanto tempo leva para isso ser concluído.
- `fadeIn`: O mesmo, faz a tela surgir a partir do preto.
___
# Atores
- `addActor`: Adiciona um personagem à cena atual. 
    - `pose`: número que define a pose inicial do personagem.
    - `sprite`: texto que indica o recurso de sprite a ser utilizado pelo personagem *(deve ser "sTalksprites_Vanny" ou "sTalksprites_Michael")*.
- `setActor`: Define a pose para o ator atual. 
    - `pose`: número que determina a pose para a qual o ator atualmente em foco mudará.
- `switchActor`: Altera o foco para o outro ator presente na cena. 
    - `pose`: número que determina a pose que o ator assumirá. 
    - `focus` número que define em qual ator o foco deve ser colocado *(deve ser 0 para o ator principal e 1 para o ator secundário)*. 
    - `sprite` é uma variável opcional, uma string que determina o sprite que o ator terá. Deve ser utilizada apenas ao inicializar o ator secundário *(ou seja, na primeira vez que esta função for chamada)*.
- `removeActor`: Remove o ator atual da cena.
___
# Progressão
- `salvage`: Avança para a próxima sequência de recuperação *(Salvage)*.
- `credits`: Vai para a tela de créditos do jogo.
- `night6`: Vai para a sexta noite. 
    - `route`: se refere à rota para acessar a sexta noite. Deve ser "vanny" ou "michael".
___
# História
- `talbertReveal`: Revela o jogador que está na posse dos arquivos do Talbert, como parte da cena da quinta noite na rota Ultimate.
- `talbertPuppet`: O mesmo, momento da transição para a cena em que a Marionete paira sobre o jogador.
- `talbert`: Vai para a cena em que o jogador lê os arquivos de Talbert.
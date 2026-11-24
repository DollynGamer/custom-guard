# Introdução

Existem várias funções em **Frickbear's**. Neste documento, iremos mostrar cada uma delas, conforme documentadas pelo próprio desenvolvedor nos arquivos `README.txt`, `README_ForParameters.txt` e `SPOILER_README.txt`.

___
# Áudio

- `playSound`: Reproduz um efeito sonoro.
    - `sound`: Refere-se a um recurso sonoro no jogo.
    - `priority`: Número que define a prioridade do canal para o som *(todas as instâncias disso são 10 no jogo, então você pode deixar por isso mesmo se não entender!)*.
    - `loop`: Determina se o som irá repetir ou não. Normalmente definido como falso.
    - `volume`: Número que determina o volume/ganho do som *(0 = 0% do volume, 0.5 = 50% do volume e 1 = 100% do volume)*.
- `stopSound`: Interrompe um efeito sonoro que está tocando atualmente.
    - `sound`: Tem o mesmo significado mencionado acima.
- `playMusic`: Reproduz uma faixa musical.
    - `track`: Refere-se a um recurso sonoro dentro do jogo. Geralmente, músicas possuem o prefixo "mus_".
    - `volume`: Tem o mesmo significado mencionado acima.
- `fadeMusic`: Altera gradualmente o volume de um som para um novo nível ao longo de um determinado período de tempo. Geralmente utilizado para faixas musicais, mas funciona com qualquer tipo de som!
    - `sound`: Refere-se ao recurso sonoro *(asset)* cujo volume será alterado.
    - `newVolume`: Número que define o novo nível de volume do som. Utiliza a mesma métrica mencionada anteriormente.
    - `ms`: Número que representa o tempo, **em milissegundos**, necessário para realizar essa alteração de volume. 1000ms = 1 segundo.

___
# Tela

- `fadeOut`: A tela escurece até ficar preta.
    - `seconds`: Número que determina quanto tempo leva para isso ser concluído.
- `fadeIn`: O mesmo, mas faz a tela surgir a partir do preto.

___
# Atores

- `addActor`: Adiciona um personagem à cena atual.
    - `pose`: Número que define a pose inicial do personagem.
    - `sprite`: Texto que indica o recurso de sprite a ser utilizado pelo personagem *(deve ser "sTalksprites_Vanny" ou "sTalksprites_Michael")*.
- `setActor`: Define a pose do ator atual.
    - `pose`: Número que determina a pose para a qual o ator atualmente em foco mudará.
- `switchActor`: Altera o foco para o outro ator presente na cena.
    - `pose`: Número que determina a pose que o ator assumirá.
    - `focus`: Número que define em qual ator o foco deve ser colocado *(deve ser 0 para o ator principal e 1 para o ator secundário)*.
    - `sprite`: Variável opcional, uma string que determina o sprite que o ator terá. Deve ser utilizada apenas ao inicializar o ator secundário *(ou seja, na primeira vez que esta função for chamada)*.
- `removeActor`: Remove o ator atual da cena.

___
# Progressão

- `salvage`: Avança para a próxima sequência de recuperação *(Salvage)*.
- `credits`: Vai para a tela de créditos do jogo.
- `night6`: Vai para a sexta noite.
    - `route`: Refere-se à rota para acessar a sexta noite. Deve ser "vanny" ou "michael".

___
# História

- `talbertReveal`: Revela o jogador que está na posse dos arquivos do Talbert, como parte da cena da quinta noite na rota Ultimate.
- `talbertPuppet`: O mesmo, mas referente ao momento da transição para a cena em que a Marionete paira sobre o jogador.
- `talbert`: Vai para a cena em que o jogador lê os arquivos de Talbert.
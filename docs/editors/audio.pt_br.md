# Introdução

Esse é um editor bem simples, com foco exclusivamente em áudios, como músicas e falas. Você pode tanto adicionar novos áudios *(para falas personalizadas)* quanto trocar os que já existem nos arquivos.

**OBSERVAÇÃO:** Diferente do controle deslizante do [editor de propriedades](../editors/properties.md), o ajuste de som é **totalmente local**. Isso significa que deixar o volume muito baixo ou muito alto **não vai alterar o volume no jogo normal!**
___
# Falas

Todos são arquivos no formato `.ogg`, acompanhados por um arquivo `.txt` correspondente para as legendas. Eles estão armazenados na pasta "**voicelines**".

Vale ressaltar que, caso você não consiga encontrar ou gravar falas para o seu guarda, basta deixar essa pasta vazia, e o jogo continuará funcionando perfeitamente.

**OBSERVAÇÃO:** O nome deve ser, por exemplo, `voc_selection_01` *(02, 03, etc.)* da fala. Você pode incluir quantas falas de cada tipo desejar, apenas certifique-se de numerar todas elas!

- `voc_selection_.ogg` *Seleção*: Falas reproduzidas ao selecionar este guarda ou ao recrutá-lo na loja.
- `voc_die_.ogg` *Morte*: Falas reproduzidas ao perder uma vida.
- `voc_gameover_.ogg` *Game Over*: Frases exibidas na tela de resultados ao perder uma partida.
- `voc_victory_.ogg` *Vitória*: Frases exibidas na tela de resultados ao concluir uma partida com sucesso.
- `voc_salvageopening.ogg` *Abertura do Salvage*: A fala dita por um determinado chefe, em substituição à frase habitual: "Ora, veja só quem está aqui!".

Os campos de texto contêm as legendas propriamente ditas, enquanto os valores numéricos associados a eles indicam o momento *(timestamp)* em que cada fala é reproduzida. *(O primeiro item deve sempre ter um timestamp igual a 0.)* Você pode adicionar quantas linhas forem necessárias.

___
# Músicas

Lembrando que esse editor é apenas para **trocar, adicionar e remover músicas ou efeitos sonoros**. Caso queira modificar algum valor extra, entre no menu de [Propriedades](app://properties). Se tiver alguma dúvida sobre os valores, acesse a [documentação do editor de propriedades](../editors/properties.md).

- `musIntro.ogg`: Permite personalizar o tema musical que é reproduzido durante a introdução do seu guarda na tela de título.
- `sfxGameOver.ogg`: O mesmo que o anterior, mas referente ao tema que toca ao morrer para um animatrônico.
- `sfxVictory.ogg`: O mesmo que o anterior, mas quando você completa uma noite. Lembre-se de que isso substitui a faixa "6:00 AM", e **NÃO** o som do despertador.
- `sfxVictory5.ogg`: O mesmo que o anterior, mas quando você completa a quinta noite. Assim como no caso anterior, isso substitui a faixa "6:00 AM (Night 5)", mas não os sinos.
- `sfxVictory6.ogg`: O mesmo que o anterior, mas quando você completa a sexta noite.

___
# Variado

Essa categoria era para qualquer som extra que não se encaixasse como fala ou música, mas atualmente só existe um som que se encaixa nessa categoria... então... é bem vazio.

- `textsound.ogg`: Um efeito sonoro que é reproduzido sempre que o guarda fala. Recomenda-se que a duração seja igual à da amostra fornecida, para evitar que o som se sobreponha a si mesmo e fique muito mais alto dentro do jogo.
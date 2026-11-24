# Introdução

Existem vários comandos em **Frickbear's**. Neste documento, iremos mostrar cada um deles, conforme documentados pelo próprio desenvolvedor nos arquivos `README.txt`, `README_ForParameters.txt` e `SPOILER_README.txt`.

___
# Controle

- `_skip`: Pula a entrada do usuário na próxima linha de diálogo. Útil quando você quer que a fala de um personagem seja interrompida por algo.

- `_delay`: Utilizado para adiar a leitura da próxima linha de diálogo por um determinado período de tempo.

    O argumento `frames` define a duração desse atraso em termos de quadros *(frames)*. **Frickbear's** roda a 60 quadros por segundo, portanto, 60 quadros = um segundo de atraso.

- `_lock`: Impede que a próxima linha de diálogo aceite entrada do usuário para prosseguir ou acelerar a exibição da linha.

    Observe que este comando só deve ser utilizado em conjunto com o comando `_skip`!

- `_buffer`: Não produz nenhum efeito visual. Sua única finalidade é permitir a inserção de dois comandos `_func` um logo após o outro.

    Se for esse o caso, coloque um comando `_buffer` entre eles.

___
# Efeitos

- `_effect`: Aplica um efeito à linha do **diálogo anterior**.

A primeira e a última letras afetadas são definidas por meio de números nos argumentos `startingChar` e `endingChar`.

O tipo de efeito é, naturalmente, definido no argumento `type`, podendo ser "Shake" ou "Spin". Porém, apenas o efeito de Shake é utilizado no jogo.

___
# Especial

- `_prescripted_sequence`: Permite reproduzir uma de duas cenas pré-roteirizadas, ambas referentes à rota "Ultimate". São elas:
    - `mci`: Reproduz a cena em que Vanny explica o Incidente das Crianças Desaparecidas *(Missing Children Incident)* na quarta noite.
    - `talbert`: Reproduz a cena em que os três personagens coadjuvantes discutem entre si na quinta noite *(começando com a habitual última fala do guarda antes disso acontecer)*.

- `_money`: Acessa o diálogo que ocorre quando um jogador atende, simultaneamente, aos requisitos para a rota do dinheiro *(Money route)* e para outra rota.

- `_option`: Esse valor não foi documentado pelo desenvolvedor e **não é recomendado utilizá-lo! Apenas mantenha os valores originais caso exista!** Porém, aparentemente, seu comportamento é o seguinte: você consegue definir o nome da opção *(Exemplo: Michael)* e o que acontecerá se você escolher essa opção *(Exemplo: ChoiceConfirmUlt_Good)*.

___
# Containers

- `_func`: Talvez este seja o comando mais complexo disponível: ele aceita uma lista de [funções](../editors/dialogues_functions.md) para serem executadas ao chegar nesta linha.

Observe que você não deve colocar dois ou mais comandos `_func` em sequência, pois o jogo executará apenas o último deles.

Se precisar executar várias [funções](../editors/dialogues_functions.md), inclua todas elas no mesmo comando ou, caso seja necessário, utilize `_buffer`.

Lembre-se de que este comando **NÃO** pode executar outros comandos! Ele serve apenas para executar [funções](../editors/dialogues_functions.md) específicas. **Não confunda as coisas!**

`_split`:

Talvez este seja o segundo comando mais complexo disponível. Na verdade, pode ser até o mais complexo.

A menos que você se sinta confiante ao usar este comando, recomendo não mexer nele. Todas as ramificações da história no jogo já estão incluídas nos scripts do modelo, portanto, basta editar o texto conforme necessário.

Este comando permite criar caminhos ramificados no script com base em condições da história. É possível usar ramificações dentro de outras ramificações *(aninhadas)*! Sinta-se à vontade para utilizá-las, caso precise.

`isGlobalScope?` define se o dado referenciado no próximo argumento deve ser tratado como uma variável global. Caso contrário, ele buscará o valor em uma estrutura *(struct)* predefinida, explicada no argumento seguinte.

`dataName` é o nome da variável ou dado que será comparado com o argumento seguinte.

Se o argumento anterior for verdadeiro *(true)*, este campo deve ser uma referência a uma variável global, como "**global.Night**". Caso contrário, ele deve referenciar um dos valores de dados predefinidos, listados abaixo:

- `IsGood`: O jogador está, no momento, na rota "Boa" *(Good route)*? *(Isso significa que ele coletou todas as máscaras até a noite atual.)*
- `IsEvil`: O jogador está, no momento, na rota "Má" *(Evil route)*? *(Recuperou todos os animatrônicos da Vanny até esta noite.)*
- `IsUltimate`: O jogador está, no momento, na rota "Ultimate"? *(Refere-se às rotas "Boa" e "Má". A rota "Dinheiro" não é considerada.)*
- `WasGood`: O jogador esteve anteriormente na rota "Boa"? *(Estava coletando todas as máscaras, embora não precise estar coletando-as no momento.)*
- `WasEvil`: O jogador esteve anteriormente na rota "Má"? *(Estava recuperando todos os animatrônicos da Vanny, embora não precise estar recuperando-os no momento.)*
- `WasUltimate`: O jogador esteve anteriormente na rota "Ultimate"? *(Estava na rota "Ultimate", mas parou de coletar os conjuntos de itens necessários.)*
- `HasTalbert`: O jogador possui, no momento, os arquivos de Talbert *(Talbert's files)*?

`valueToCompare` é bem mais simples: trata-se apenas do valor a ser comparado com `dataName`.

`isEqualPath` e `isDifferentPath` representam diferentes conjuntos de diálogos que são exibidos dependendo de como os valores de `dataName` e `valueToCompare` se relacionam *(ou seja, se são iguais ou diferentes)*.
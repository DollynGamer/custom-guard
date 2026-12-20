# English

You can modify this folder if you want, but I'd recommend sticking to the **characters folder**.

If you want to add your own custom guard icons, place them in the **mods folder**. Then, open `characters.json` and add your guard's ID, name, and icon. You can also add aliases if you want!

**Example:**

```json
"michael": {
    "name": "Michael",
    "icon": "michael",
    "aliases": [
        "Hooded Man"
    ]
}
```

Or, if you don't want to use aliases:

```json
"michael": {
    "name": "Michael",
    "icon": "michael"
}
```

You can also add multiple aliases. Just separate each one with a comma:

```json
"aliases": [
    "Hooded Man",
    "Man",
    "Hooded"
]
```

*(Don't forget to add a comma after the closing `}` if you're adding more characters to the file!)*

Make sure the `icon` value matches the exact name of the image you added to the **mods/icons** folder, otherwise it won't work!

*(You don't need to add `.png` at the end of the value!)*

Now, whenever you or someone else types **Michael**, **Hooded Man**, **Man**, or **Hooded** into a name field, the **michael** icon should appear automatically!

# Português (Brasil)

Você pode modificar esta pasta se quiser, mas recomendo mexer apenas na pasta **characters**.

Se quiser adicionar seus próprios ícones de personagens, coloque-os na pasta **mods**. Depois, abra o arquivo `characters.json` e adicione o ID, o nome e o ícone do seu personagem. Você também pode adicionar aliases (nomes alternativos), se quiser!

**Exemplo:**

```json
"michael": {
    "name": "Michael",
    "icon": "michael",
    "aliases": [
        "Hooded Man"
    ]
}
```

Ou, se não quiser usar aliases:

```json
"michael": {
    "name": "Michael",
    "icon": "michael"
}
```

Você também pode adicionar vários aliases. Basta separar cada um com uma vírgula:

```json
"aliases": [
    "Hooded Man",
    "Man",
    "Hooded"
]
```

*(Não se esqueça de adicionar uma vírgula depois do `}` de fechamento se for adicionar mais personagens ao arquivo!)*

Certifique-se de que o valor de `icon` tenha exatamente o mesmo nome da imagem que você adicionou à pasta **mods/icons**, caso contrário, não vai funcionar!

*(Não precisa adicionar `.png` no final do valor!)*

Agora, sempre que você ou outra pessoa digitar **Michael**, **Hooded Man**, **Man** ou **Hooded** em um campo de nome, o ícone **michael** deverá aparecer automaticamente!
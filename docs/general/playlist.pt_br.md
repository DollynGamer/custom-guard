# Sistema de Playlist

O sistema de **Playlist** permite criar playlists personalizadas para o Ultra Custom Guard, utilizando arquivos de áudio locais ou músicas importadas do YouTube.

Além das músicas, você pode personalizar a aparência da playlist, escolhendo uma capa para o álbum e uma imagem para o disco que ficará girando durante a reprodução.

___
# Criação de Playlists

Existem diferentes maneiras de adicionar músicas à sua playlist. A seguir, explicaremos cada uma delas.

### Arquivos Locais

Esta é a maneira padrão de adicionar músicas. Basta selecionar um arquivo de áudio compatível (`.mp3`, `.wav`, `.ogg`, `.m4a` ou `.flac`) para adicioná-lo à lista de faixas.

Quando uma música é selecionada, o **Ultra Custom Guard** utiliza automaticamente o nome do arquivo como **Título da faixa**. Você pode modificar esse título posteriormente.

Arquivos locais não possuem um compositor definido automaticamente. Caso queira, você pode preencher o campo **Compositor** manualmente.

**O que acontece com os arquivos importados?**

Os arquivos originais não são movidos nem modificados. Quando a playlist é salva, o **Ultra Custom Guard** cria uma cópia da música dentro da pasta de arquivos personalizados do aplicativo:

`data/playlists/custom_assets`

*(você pode encontrar eles em `C:\Users\YOUR_USER\AppData\Roaming\Ultra Custom Guard\Ultra Custom Guard\data\playlists\custom_assets`)*

O aplicativo utiliza essa cópia para reproduzir a música, permitindo que você mova ou exclua o arquivo original sem afetar a playlist.

### YouTube

Este recurso permite adicionar músicas a partir de vídeos do YouTube. Basta fornecer o link do vídeo para que o **Ultra Custom Guard** obtenha suas informações e faça o download do áudio.

Entretanto, o YouTube pode exigir autenticação em algumas situações. Por isso, existem diferentes opções para lidar com os cookies:

### Não utilizar cookies do navegador

O **Ultra Custom Guard** tentará acessar o vídeo sem utilizar cookies de autenticação.

É a opção mais simples e não exige nenhuma configuração adicional. Entretanto, alguns vídeos podem não estar disponíveis sem autenticação, e o YouTube pode bloquear determinadas solicitações.

### Importar arquivo de cookies

Permite utilizar um arquivo `cookies.txt` exportado do seu navegador para autenticar as solicitações ao YouTube.

Para utilizar essa opção:

1. Abra o navegador no qual você está conectado à sua conta do YouTube.
2. Utilize uma extensão compatível para exportar os cookies do YouTube no formato **Netscape**. *(Eu uso [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/cclelndahbckbenkjhflpdbgdldlbecc?utm_source=item-share-cb))*
3. Salve o arquivo exportado. Neste exemplo, utilizaremos o nome `cookies.txt`, mas qualquer nome funciona.
4. No **Ultra Custom Guard**, selecione a opção **Importar arquivo de cookies**.
5. Clique em **Selecionar cookies.txt** e escolha o arquivo exportado.

O arquivo precisa utilizar o formato **Netscape** para que o **yt-dlp** consiga interpretá-lo.

**Cuidados com o arquivo:**

- Cookies podem conter informações que permitem acessar sua sessão do YouTube. Trate esse arquivo como uma informação privada.
- Nunca compartilhe seu `cookies.txt` com outras pessoas.
- Não envie o arquivo para o GameBanana ou outros serviços públicos, incluindo relatórios de bugs e solicitações de suporte.
- Caso os cookies expirem ou deixem de funcionar, exporte um novo arquivo pelo navegador.

O **Ultra Custom Guard** cria uma cópia temporária do arquivo durante a operação e tenta removê-la quando o processo termina. O arquivo original não é modificado.

### Navegadores

Permite utilizar os cookies armazenados localmente em um navegador instalado no Windows.

O **Ultra Custom Guard** procura automaticamente navegadores compatíveis em locais conhecidos do sistema e no Registro do Windows. Apenas os navegadores encontrados são apresentados na lista de seleção.

Ao escolher um navegador, o **yt-dlp** tentará acessar os cookies armazenados nele para autenticar as solicitações ao YouTube.

**Importante:** encontrar um navegador instalado não significa que será possível acessar seus cookies. Alguns navegadores podem utilizar mecanismos de proteção que impedem a descriptografia dos dados.

Por exemplo, o Google Chrome e o Microsoft Edge podem apresentar erros relacionados ao **DPAPI**, um mecanismo de proteção de dados do Windows.

Caso isso aconteça, recomendamos tentar outro navegador ou utilizar a opção de importar um arquivo `cookies.txt`.

A detecção é feita independentemente da autenticação. Ou seja, um navegador pode aparecer na lista mesmo que não possua uma sessão do YouTube ativa ou que seus cookies não possam ser acessados pelo **yt-dlp**.

### Como importar uma música do YouTube

Depois de selecionar uma das opções de autenticação, cole o link do vídeo no campo **Link do YouTube** e clique em **Verificar**.

Se a verificação for bem-sucedida, o **Ultra Custom Guard** apresentará os metadados encontrados:

- **Título da faixa:** título identificado para a música. Será utilizado como título da faixa na playlist.
- **Compositor:** nome do artista, criador ou canal identificado nos metadados do vídeo. Essa informação é preenchida automaticamente, mas pode não corresponder ao compositor original da música.

Confira as informações e, caso esteja tudo certo, clique em **Importar**.

O **Ultra Custom Guard** fará o download do áudio, converterá o arquivo para `.mp3` e o adicionará à playlist. O arquivo final será armazenado diretamente na pasta de músicas personalizadas do aplicativo.

Os arquivos temporários utilizados durante o processo são removidos para evitar o acúmulo de arquivos desnecessários.

**Observação:** a utilização de cookies não garante que todos os vídeos poderão ser importados. Restrições do próprio YouTube, problemas de autenticação ou indisponibilidade do vídeo ainda podem impedir o download.

___
# Personalização

Além das músicas, você pode personalizar a aparência da sua playlist através dos seguintes campos:

- **Nome da Playlist:** permite definir o nome da sua playlist. Recomendo utilizar um nome simples e pequeno para facilitar a identificação.
- **Capa do álbum:** permite selecionar uma imagem que será utilizada como capa da playlist. Recomendo uma imagem quadrada de 650x650 pixels ou superior. Caso queira, você pode utilizar como inspiração os arquivos disponíveis em `assets/playlist/albums`.
- **Imagem do disco:** permite selecionar uma imagem para o disco giratório durante a reprodução. Assim como a capa do álbum, recomendo uma imagem quadrada de 650x650 pixels ou superior. Um exemplo pode ser encontrado em `assets/playlist/discs`.

### Importação de imagens

Assim como acontece com as músicas locais, as imagens originais não são movidas nem modificadas.

Quando a playlist é salva, o **Ultra Custom Guard** cria cópias das imagens selecionadas nas seguintes pastas:

- Capas de álbuns: `data/playlists/custom_assets/albums`
- Imagens dos discos: `data/playlists/custom_assets/discs`

Dessa maneira, você pode mover ou excluir as imagens originais sem afetar as playlists criadas.

Os arquivos personalizados são identificados internamente pelo aplicativo, que mantém suas referências para utilizá-los posteriormente.

### Organização e armazenamento

As playlists personalizadas e seus arquivos ficam organizados dentro da pasta de dados do aplicativo:

```text
data/
└── playlists/
    ├── custom_playlists.json
    └── custom_assets/
        ├── albums/
        ├── discs/
        └── musics/
```

O arquivo `custom_playlists.json` armazena as informações das playlists criadas, incluindo os nomes, as faixas e as referências aos arquivos utilizados.

As pastas `albums`, `discs` e `musics` armazenam as cópias dos arquivos importados pelo usuário.

**Atenção:** não recomendamos modificar ou excluir manualmente esses arquivos, pois isso pode fazer com que uma playlist deixe de encontrar suas músicas ou imagens.

Quando arquivos personalizados deixam de ser utilizados pelas playlists, o **Ultra Custom Guard** possui um sistema de limpeza que pode removê-los para evitar o acúmulo de conteúdo desnecessário.

___
# Finalizando a Playlist

Depois de preencher todos os campos necessários e adicionar pelo menos uma faixa, você poderá criar sua playlist.

Após salvá-la, ela ficará disponível na lista de playlists personalizadas e poderá ser utilizada durante a reprodução de músicas no **Ultra Custom Guard**.

___
# Observações

Se você não confia em importar seu `cookies.txt`, isso é totalmente compreensível. Afinal, é um arquivo que contém informações pessoais. Nesse caso, você pode utilizar as outras opções disponíveis ou simplesmente baixar a música manualmente e importá-la para o aplicativo.

Caso queira verificar se a limpeza automática removeu os arquivos temporários, você também pode fazer isso manualmente.

Para isso:

1. Feche o Ultra Custom Guard.
2. Pressione `Win + R`.
3. Digite `%temp%` e pressione Enter.
4. Procure por pastas com o nome iniciado em `ucg_youtube_cookies_`.
5. Exclua essas pastas, caso ainda existam.

**Importante:** não é necessário excluir outras pastas ou arquivos dessa localização. Remova somente as pastas temporárias relacionadas ao **Ultra Custom Guard**.

Caso queira entender melhor o que é o **yt-dlp**, consulte seu repositório oficial:

[yt-dlp – GitHub](https://github.com/yt-dlp/yt-dlp)

Caso queira entender melhor os erros envolvendo Chrome e Edge, consulte os links abaixo:

- [Erros quando o Chrome ou um navegador baseado em Chromium está aberto no Windows](https://github.com/yt-dlp/yt-dlp/issues/7271)
- [Falha na descriptografia com DPAPI](https://github.com/yt-dlp/yt-dlp/issues/10927)

O **DPAPI (Data Protection API)** é um mecanismo de segurança do Windows utilizado para proteger informações armazenadas por aplicativos. Alguns navegadores utilizam essa proteção para armazenar seus cookies, o que pode impedir que ferramentas externas, como o **yt-dlp**, consigam descriptografá-los.

Esse problema não significa necessariamente que seu navegador esteja danificado ou que sua conta tenha algum problema. Trata-se de uma limitação relacionada ao acesso aos dados protegidos pelo Windows.
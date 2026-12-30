# Playlist System

The **Playlist** system allows you to create custom playlists for Ultra Custom Guard using local audio files or music imported from YouTube.

Besides the music itself, you can customize the playlist's appearance by choosing an album cover and an image for the disc that spins during playback.

---

# Creating Playlists

There are different ways to add music to your playlist. Let's go through each of them.

### Local Files

This is the standard way to add music. Simply select a compatible audio file (`.mp3`, `.wav`, `.ogg`, `.m4a`, or `.flac`) to add it to the track list.

When a song is selected, **Ultra Custom Guard** automatically uses the file name as the **Track Title**. You can change this title later.

Local files don't have a composer assigned automatically. If you want, you can fill in the **Composer** field manually.

**What happens to imported files?**

The original files are never moved or modified. When the playlist is saved, **Ultra Custom Guard** creates a copy of the song inside the application's custom files folder:

`data/playlists/custom_assets`

*(You can find this folder at `C:\Users\YOUR_USER\AppData\Roaming\Ultra Custom Guard\Ultra Custom Guard\data\playlists\custom_assets`)*

The application uses this copy to play the music, so you can move or delete the original file without affecting your playlist.

### YouTube

This feature allows you to add music from YouTube videos. Simply provide the video link, and **Ultra Custom Guard** will retrieve its information and download the audio.

However, YouTube may require authentication in certain situations. That's why there are different options for handling cookies:

### Don't use browser cookies

**Ultra Custom Guard** will try to access the video without using authentication cookies.

This is the simplest option and doesn't require any additional setup. However, some videos may not be available without authentication, and YouTube may block certain requests.

### Import a cookies file

This option allows you to use a `cookies.txt` file exported from your browser to authenticate requests to YouTube.

To use this option:

1. Open the browser where you're signed in to your YouTube account.
2. Use a compatible extension to export YouTube cookies in **Netscape** format. *(I personally use [Get cookies.txt LOCALLY](https://chromewebstore.google.com/detail/cclelndahbckbenkjhflpdbgdldlbecc?utm_source=item-share-cb))*
3. Save the exported file. For this example, we'll call it `cookies.txt`, but any file name will work.
4. In **Ultra Custom Guard**, select the **Import cookies file** option.
5. Click **Select cookies.txt** and choose the exported file.

The file must use the **Netscape** format so that **yt-dlp** can read it.

**A few things to keep in mind:**

- Cookies may contain information that allows someone to access your YouTube session. Treat this file as private information.
- Never share your `cookies.txt` file with other people.
- Don't upload the file to GameBanana or any other public service, including bug reports or support requests.
- If your cookies expire or stop working, export a new file from your browser.

**Ultra Custom Guard** creates a temporary copy of the file during the operation and attempts to delete it when the process finishes. The original file is never modified.

### Browsers

This option allows you to use cookies stored locally in a browser installed on Windows.

**Ultra Custom Guard** automatically searches for supported browsers in common system locations and the Windows Registry. Only browsers that are found will appear in the selection list.

After selecting a browser, **yt-dlp** will try to access its stored cookies to authenticate requests to YouTube.

**Important:** detecting an installed browser doesn't necessarily mean its cookies can be accessed. Some browsers may use protection mechanisms that prevent their data from being decrypted.

For example, Google Chrome and Microsoft Edge may encounter errors related to **DPAPI**, a Windows data protection mechanism.

If this happens, we recommend trying another browser or using the option to import a `cookies.txt` file.

Browser detection is completely separate from authentication. In other words, a browser may appear in the list even if you're not currently signed in to YouTube or its cookies cannot be accessed by **yt-dlp**.

### Importing a song from YouTube

After selecting one of the authentication options, paste the video link into the **YouTube Link** field and click **Verify**.

If verification is successful, **Ultra Custom Guard** will display the retrieved metadata:

- **Track Title:** the title identified for the song. This will be used as the track title in your playlist.
- **Composer:** the name of the artist, creator, or channel identified in the video's metadata. This information is filled in automatically, but it may not match the song's actual composer.

Check the information and, if everything looks good, click **Import**.

**Ultra Custom Guard** will download the audio, convert it to `.mp3`, and add it to your playlist. The final file will be stored directly in the application's custom music folder.

Temporary files used during the process are removed to prevent unnecessary file buildup.

**Note:** using cookies doesn't guarantee that every video can be imported. YouTube restrictions, authentication issues, or video unavailability may still prevent the download.

---

# Customization

Besides the music, you can customize your playlist's appearance using the following fields:

- **Playlist Name:** allows you to set your playlist's name. I recommend keeping it short and simple to make it easier to identify.
- **Album Cover:** allows you to choose an image to use as the playlist's cover. I recommend using a square image of 650x650 pixels or larger. If you need some inspiration, you can check out the files in `assets/playlist/albums`.
- **Disc Image:** allows you to choose an image for the spinning disc during playback. Just like the album cover, I recommend using a square image of 650x650 pixels or larger. You can find an example in `assets/playlist/discs`.

### Importing Images

Just like with local music files, the original images are never moved or modified.

When the playlist is saved, **Ultra Custom Guard** creates copies of the selected images in the following folders:

- Album covers: `data/playlists/custom_assets/albums`
- Disc images: `data/playlists/custom_assets/discs`

This means you can move or delete the original images without affecting your playlists.

Custom files are identified internally by the application, which keeps track of their references for later use.

### Organization and Storage

Custom playlists and their files are organized inside the application's data folder:

```text
data/
└── playlists/
    ├── custom_playlists.json
    └── custom_assets/
        ├── albums/
        ├── discs/
        └── musics/
```

The `custom_playlists.json` file stores information about your playlists, including their names, tracks, and references to the files being used.

The `albums`, `discs`, and `musics` folders contain copies of the files imported by the user.

**Warning:** we don't recommend manually modifying or deleting these files, as doing so may cause a playlist to lose access to its music or images.

When custom files are no longer being used by any playlists, **Ultra Custom Guard** has a cleanup system that can remove them to prevent unnecessary file buildup.

---

# Finishing Your Playlist

Once you've filled in all the required fields and added at least one track, you'll be able to create your playlist.

After saving it, your playlist will be available in the custom playlist list and can be used during music playback in **Ultra Custom Guard**.

---

# Notes

If you don't feel comfortable importing your `cookies.txt` file, that's completely understandable. After all, it's a file containing personal information. In that case, you can use the other available options or simply download the music manually and import it into the application.

If you want to check whether the automatic cleanup removed the temporary files, you can also do this manually.

To do so:

1. Close Ultra Custom Guard.
2. Press `Win + R`.
3. Type `%temp%` and press Enter.
4. Look for folders whose names start with `ucg_youtube_cookies_`.
5. Delete those folders if they still exist.

**Important:** there's no need to delete any other folders or files in that location. Only remove the temporary folders related to **Ultra Custom Guard**.

If you want to learn more about **yt-dlp**, check out its official repository:

[yt-dlp – GitHub](https://github.com/yt-dlp/yt-dlp)

If you want to learn more about the errors involving Chrome and Edge, check out the links below:

- [Errors when Chrome or a Chromium-based browser is open on Windows](https://github.com/yt-dlp/yt-dlp/issues/7271)
- [DPAPI decryption failure](https://github.com/yt-dlp/yt-dlp/issues/10927)

**DPAPI (Data Protection API)** is a Windows security mechanism used to protect information stored by applications. Some browsers use this protection to store their cookies, which may prevent external tools like **yt-dlp** from decrypting them.

This issue doesn't necessarily mean your browser is damaged or that there's something wrong with your account. It's a limitation related to accessing data protected by Windows.
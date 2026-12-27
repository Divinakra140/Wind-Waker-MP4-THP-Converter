# **Wind Waker MP4-THP Converter**

- This is a little converter for the pre-rendered cutscenes of The Legend of Zelda: The Wind Waker for the GameCube. These are movies, not scenes that the game plays with its own characters.
- It turns a normal movie file into a .thp file, which is the kind of movie the game can play. You can make the movie in Blender or in any other program. It takes mp4, mov, mkv, avi and most other movie files, with their sound.
- There are only two prerendered thp movies in the game: the intro tapestry and the credits at the end. The rest of the in game cutscenes are STB.
- For the cutscenes that the game plays with its own characters, there is the [WW-STB-Cutscene-Editor](https://github.com/Divinakra140/WW-STB-Cutscene-Editor).

## What you need

- You need a Windows computer or a Mac, and Python 3, which is free at [python.org](https://www.python.org/). You also need the files of your own copy of the game. There are no game files in here.
- The first time you start it, it asks if it may download a few free helpers. That needs the internet and only happens once.
- The three free helpers needed are ffmpeg, NumPy and Pillow and this tool downloads them on its own into the folder that the tool operates out of, so they can easily be deleted after use.

## How to use it on Windows

- Download Wind-Waker-MP4-THP-Converter.zip from the Releases page and unpack it.
- Double-click "Movie converter (Windows).bat". If Windows shows a warning, click More info and then Run anyway.
- Drag your movie into the window and press Enter. You can also drop your movie right onto the .bat file.

## How to use it on a Mac

- Download Wind-Waker-MP4-THP-Converter.zip from the Releases page and unpack it.
- Double-click "Movie converter (Mac).command". If the Mac doesn't want to open it, go to System Settings, Privacy & Security, scroll down and click Open Anyway.
- Drag your movie into the window and press Enter.

## What happens next

- It asks where the movie should play. Type 1 or 2 and press Enter.
- 1 is for the normal game with its 4:3 picture.
- 2 is for a widescreen patched version of the game with a 16:9 picture. It looks squeezed on the computer, and the game stretches it to the right shape.
- The new file ends in .thp and is in the same folder as your movie. Your movie itself isn't changed.

## How to put it into the game

- The movies are in files/thpdemo of your extracted game. title_loop.thp plays when you wait long enough on the title screen, and end_st_epilogue.thp is the credits.
- Give your new file the name of the movie you want to replace and copy it over the old one. Keep a copy of the old one first.

## Good to know

- Your movie can have any size and speed. It gets changed to 29.97 pictures per second, which is what the game uses. If the shape doesn't fit, it gets black bars, so nothing is stretched or cut off.
- Every minute of movie takes up to about 100 MB.
- Blender leaves the sound out unless you switch it on. In the output settings, pick FFmpeg video and MPEG-4, and set Audio Codec to AAC. If there's no sound in your movie, it will be silent in the game.

## License

- You can use, change and share this tool for free. If you share a changed version, share its source under the same license too. The full text is in the file LICENSE, which is the GNU General Public License, version 3.

## Thank you

- The helpers it downloads are ffmpeg, NumPy and Pillow. Thank you to the people who make them!

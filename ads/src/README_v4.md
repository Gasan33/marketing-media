# Rolefora · Three Wishes · v4

## What to open

Open Three-Wishes-v4.blend in Blender 4.3.2 or a compatible version. The project contains editable 3D sets, characters, camera animation and timeline markers. Enter camera view and press Space to preview. The Blender file is the 3D pass. The sky, phone screens, captions, grade and end card are added by compose.py. The screen insert and closing card occupy the blank ranges at frames 577–696 and 901–960.

Use Three-Wishes-Storyboard.md for the English and Gulf Arabic dialogue. The same shot table is in shots.json. Editing the table does not rewrite the animation. Timed captions live in DIALOGUE in compose.py, with the short edit defined by shortmap and its own cue list. The final films have a score and sound effects without spoken narration.

## Export

Extract the full archive. Run the commands from that directory. The render needs about 4 GB of free space. Use Python 3.12 with a Pillow build that includes libraqm for Arabic, Blender 4.3.2, FFmpeg with libx264 and AAC, NumPy and SciPy. Set the current directory as the working directory in any launcher.

```sh
python -m pip install Pillow numpy scipy
python -c "from PIL import features; assert features.check('raqm')"
blender -b Three-Wishes-v4.blend -P render.py
python score.py
python render_movie.py
python mux.py
```

The rendered MP4s are in deliver. The short edit and both languages share the same animation pass. To revise a caption, re-run only the last two commands with the original renders and scores still in place. To change the 3D performance, adjust the keys in Blender, save and rerun render.py. The vector captions update at 24 fps. The 3D acting is animated on twos, with 12 unique poses per second in the finished edit. The uncompressed intermediate files are not required for storage.

## Character and story

The genie’s first answer sets a boundary. The useful thing he gives Sami is a question. Sami supplies the evidence for his own CV. The invitation is a fictional outcome one week later. Keep the dramatization text in the invitation sequence and at the end. The job post and editor are illustrative. Preserve the three approved claims and use no employer marks.

## Credits

Adapted from the supplied Three Wishes v3 brief and original desert concept for Rolefora. New 3D production, music and compositing for this cut. The source folder includes font license notices. The two WAV tracks can be recreated from score.py.
